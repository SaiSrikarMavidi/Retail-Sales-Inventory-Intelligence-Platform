import pandas as pd
import numpy as np

def load_clean_data(filepath='../data/cleaned/retail_clean.csv'):
    """Load the cleaned retail dataset."""
    df = pd.read_csv(filepath, parse_dates=['InvoiceDate'])
    return df

def get_revenue_summary(df, start_date=None, end_date=None):
    """
    Calculate high-level revenue KPIs.
    
    Args:
        df: The cleaned DataFrame
        start_date: Optional start date filter (string like '2011-01-01')
        end_date: Optional end date filter (string like '2011-12-31')
    
    Returns:
        Dictionary of KPI values
    """
    if start_date:
        df = df[df['InvoiceDate'] >= start_date]
    if end_date:
        df = df[df['InvoiceDate'] <= end_date]
    
    total_revenue = df['Revenue'].sum()
    total_orders = df['InvoiceNo'].nunique()
    total_customers = df['CustomerID'].nunique()
    avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
    
    return {
        'total_revenue': round(float(total_revenue), 2),
        'total_orders': int(total_orders),
        'total_customers': int(total_customers),
        'avg_order_value': round(float(avg_order_value), 2)
    }



def get_top_products(df, n=10, metric='revenue'):
    """Get top N products by revenue or quantity sold."""
    if metric == 'revenue':
        result = (df.groupby(['StockCode', 'Description'])['Revenue']
                  .sum()
                  .sort_values(ascending=False)
                  .head(n)
                  .reset_index())
        result.columns = ['stock_code', 'description', 'total_revenue']
    elif metric == 'quantity':
        result = (df.groupby(['StockCode', 'Description'])['Quantity']
                  .sum()
                  .sort_values(ascending=False)
                  .head(n)
                  .reset_index())
        result.columns = ['stock_code', 'description', 'total_quantity']
    
    return result.to_dict(orient='records')


def detect_reorder_alerts(df, reorder_threshold_percentile=25):
    """
    Find products whose recent sales velocity is unusually low,
    suggesting they may be at risk of stockout or already out of stock.
    
    We use the bottom 25% of products by recent monthly revenue
    as our "at risk" threshold.
    """
    recent_df = df[df['InvoiceDate'] >= df['InvoiceDate'].max() - pd.Timedelta(days=90)]
    
    product_velocity = (recent_df.groupby(['StockCode', 'Description'])
                        .agg(
                            total_revenue=('Revenue', 'sum'),
                            total_quantity=('Quantity', 'sum'),
                            order_count=('InvoiceNo', 'nunique')
                        )
                        .reset_index())
    
    threshold = np.percentile(product_velocity['total_revenue'], reorder_threshold_percentile)
    alerts = product_velocity[product_velocity['total_revenue'] <= threshold].copy()
    alerts['alert_reason'] = 'Low recent sales velocity'
    
    return alerts.to_dict(orient='records')