from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from . import schemas
from .database import get_db

app = FastAPI(
    title="Retail Analytics API",
    description="API for accessing retail sales, inventory, and customer analytics",
    version="1.0.0",
    docs_url="/docs",       # Swagger UI lives here
    redoc_url="/redoc"      # ReDoc alternative docs UI
)

# CORS configuration
# CORS = Cross-Origin Resource Sharing
# By default, browsers block JavaScript from calling APIs on different domains
# (your HTML file is on localhost:3000, your API is on localhost:8000 - different ports = different "origin")
# This middleware tells the browser "it's okay for any origin to call this API"
# In production, you'd restrict this to your specific frontend domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "API is working"}

@app.get("/api/health", response_model=schemas.HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint.
    Returns the API status, database connectivity, and total record count.
    Use this to verify the API and database are both running correctly.
    """
    try:
        result = db.execute(text("SELECT COUNT(*) as cnt FROM fact_sales")).fetchone()
        total_records = result[0]
        return {
            "status": "healthy",
            "database": "connected",
            "total_records": total_records,
            "message": "All systems operational"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {str(e)}")
    



@app.get("/api/sales/summary", response_model=schemas.RevenueSummary, tags=["Sales"])
def get_sales_summary(
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    country: Optional[str] = Query(None, description="Filter by country"),
    db: Session = Depends(get_db)
):
    """
    Get high-level sales KPIs.
    
    Returns total revenue, order count, customer count, and average order value.
    Optionally filter by date range and/or country.
    """
    base_query = """
        SELECT 
            ROUND(SUM(f.revenue), 2) AS total_revenue,
            COUNT(DISTINCT f.invoice_no) AS total_orders,
            COUNT(DISTINCT f.customer_id) AS total_customers,
            ROUND(SUM(f.revenue) / NULLIF(COUNT(DISTINCT f.invoice_no), 0), 2) AS avg_order_value
        FROM fact_sales f
        JOIN dim_date d ON f.date_id = d.date_id
        JOIN dim_customer c ON f.customer_id = c.customer_id
        WHERE 1=1
    """
    
    params = {}
    
    if start_date:
        base_query += " AND d.full_date >= :start_date"
        params['start_date'] = start_date
    if end_date:
        base_query += " AND d.full_date <= :end_date"
        params['end_date'] = end_date
    if country:
        base_query += " AND c.country = :country"
        params['country'] = country
    
    result = db.execute(text(base_query), params).fetchone()
    
    if result is None or result[0] is None:
        raise HTTPException(status_code=404, detail="No data found for the given filters")
    
    return {
        "total_revenue": float(result[0]),
        "total_orders": int(result[1]),
        "total_customers": int(result[2]),
        "avg_order_value": float(result[3])
    }







@app.get("/api/products/top", response_model=schemas.TopProductsResponse, tags=["Products"])
def get_top_products(
    n: int = Query(10, ge=1, le=100, description="Number of top products to return"),
    metric: str = Query("revenue", description="Sort by 'revenue' or 'quantity'"),
    db: Session = Depends(get_db)
):
    """
    Get the top N products ranked by revenue or quantity sold.
    """
    if metric not in ('revenue', 'quantity'):
        raise HTTPException(status_code=400, detail="metric must be 'revenue' or 'quantity'")
    
    sort_col = "SUM(f.revenue)" if metric == "revenue" else "SUM(f.quantity)"
    
    query = f"""
        SELECT TOP :n
            p.stock_code,
            p.description,
            ROUND(SUM(f.revenue), 2) AS total_revenue,
            SUM(f.quantity) AS total_quantity
        FROM fact_sales f
        JOIN dim_product p ON f.product_id = p.product_id
        GROUP BY p.stock_code, p.description
        ORDER BY {sort_col} DESC
    """
    
    rows = db.execute(text(query), {'n': n}).fetchall()
    
    products = [
        {
            "stock_code": row[0],
            "description": row[1],
            "total_revenue": float(row[2]),
            "total_quantity": int(row[3])
        }
        for row in rows
    ]
    
    return {"count": len(products), "products": products}








@app.get("/api/inventory/alerts", tags=["Inventory"])
def get_inventory_alerts(
    severity: Optional[str] = Query(None, description="Filter by severity: critical, warning, low"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    Get products currently below their reorder point.
    Severity levels: critical (<25% of reorder point), warning (<50%), low (below reorder point).
    """
    query = """
        WITH LatestInventory AS (
            SELECT 
                i.product_id,
                i.qty_on_hand,
                i.reorder_point,
                i.is_below_reorder,
                ROW_NUMBER() OVER (PARTITION BY i.product_id ORDER BY d.full_date DESC) AS rn
            FROM fact_inventory i
            JOIN dim_date d ON i.date_id = d.date_id
        )
        SELECT 
            p.product_id,
            p.stock_code,
            p.description,
            li.qty_on_hand,
            li.reorder_point,
            CASE 
                WHEN li.qty_on_hand <= li.reorder_point * 0.25 THEN 'critical'
                WHEN li.qty_on_hand <= li.reorder_point * 0.50 THEN 'warning'
                ELSE 'low'
            END AS alert_severity
        FROM LatestInventory li
        JOIN dim_product p ON li.product_id = p.product_id
        WHERE li.rn = 1 AND li.is_below_reorder = 1
        ORDER BY li.qty_on_hand ASC
    """
    
    rows = db.execute(text(query)).fetchmany(limit)
    
    alerts = []
    for row in rows:
        alert = {
            "product_id": row[0],
            "stock_code": row[1],
            "description": row[2],
            "qty_on_hand": row[3],
            "reorder_point": row[4],
            "alert_severity": row[5]
        }
        if severity is None or alert['alert_severity'] == severity:
            alerts.append(alert)
    
    return {"count": len(alerts), "alerts": alerts}

@app.get("/api/stores/performance", tags=["Stores"])
def get_store_performance(
    top_n: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Get top performing countries/regions by revenue with full KPI breakdown."""
    query = """
        SELECT TOP :n
            c.country,
            ROUND(SUM(f.revenue), 2) AS total_revenue,
            COUNT(DISTINCT f.invoice_no) AS total_orders,
            COUNT(DISTINCT f.customer_id) AS unique_customers,
            ROUND(SUM(f.revenue) / NULLIF(COUNT(DISTINCT f.invoice_no), 0), 2) AS avg_order_value,
            RANK() OVER (ORDER BY SUM(f.revenue) DESC) AS revenue_rank
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_id = c.customer_id
        GROUP BY c.country
        ORDER BY total_revenue DESC
    """
    rows = db.execute(text(query), {'n': top_n}).fetchall()
    return [
        {
            "country": row[0],
            "total_revenue": float(row[1]),
            "total_orders": int(row[2]),
            "unique_customers": int(row[3]),
            "avg_order_value": float(row[4]),
            "revenue_rank": int(row[5])
        }
        for row in rows
    ]