from pydantic import BaseModel
from typing import Optional, List
from datetime import date

class RevenueSummary(BaseModel):
    """Response model for the /sales/summary endpoint"""
    total_revenue: float
    total_orders: int
    total_customers: int
    avg_order_value: float
    
    class Config:
        # Allows Pydantic to read data from ORM objects (SQLAlchemy models)
        # Without this, Pydantic only accepts plain dictionaries
        from_attributes = True

class ProductItem(BaseModel):
    stock_code: str
    description: str
    total_revenue: Optional[float] = None
    total_quantity: Optional[int] = None
    
    class Config:
        from_attributes = True

class TopProductsResponse(BaseModel):
    count: int
    products: List[ProductItem]

class InventoryAlert(BaseModel):
    product_id: int
    stock_code: str
    description: str
    qty_on_hand: int
    reorder_point: int
    days_of_supply: Optional[float] = None
    alert_severity: str  # 'critical', 'warning', 'low'
    
    class Config:
        from_attributes = True

class StoreKPI(BaseModel):
    country: str
    total_revenue: float
    total_orders: int
    unique_customers: int
    avg_order_value: float
    revenue_rank: int
    
    class Config:
        from_attributes = True

class HealthResponse(BaseModel):
    status: str
    database: str
    total_records: int
    message: str