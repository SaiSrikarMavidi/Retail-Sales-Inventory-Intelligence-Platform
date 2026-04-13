import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text

np.random.seed(42)  # Makes your random numbers reproducible - same seed = same random sequence

engine = create_engine('mssql+pyodbc://sa:111211@SRIKAR\\PROJECT/RetailDB?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes')

# Get all products and their average sales velocity
products_df = pd.read_sql("""
    SELECT p.product_id, p.stock_code, AVG(f.quantity) as avg_daily_qty
    FROM dim_product p
    LEFT JOIN fact_sales f ON p.product_id = f.product_id
    GROUP BY p.product_id, p.stock_code
""", engine)

# Get the last 30 dates in our dataset
dates_df = pd.read_sql("""
    SELECT TOP 30 date_id, full_date FROM dim_date 
    ORDER BY full_date DESC
""", engine)

inventory_records = []

for _, product in products_df.iterrows():
    avg_qty = product['avg_daily_qty'] if pd.notna(product['avg_daily_qty']) else 2
    reorder_point = int(avg_qty * 7)  # 7 days of sales as reorder threshold
    
    for _, date_row in dates_df.iterrows():
        qty_on_hand = max(0, int(np.random.normal(loc=avg_qty * 14, scale=avg_qty * 5)))
        is_below = 1 if qty_on_hand <= reorder_point else 0
        
        inventory_records.append({
            'date_id': date_row['date_id'],
            'product_id': int(product['product_id']),
            'qty_on_hand': qty_on_hand,
            'reorder_point': reorder_point,
            'is_below_reorder': is_below
        })

inventory_df = pd.DataFrame(inventory_records)
inventory_df.to_sql('fact_inventory', engine, if_exists='append', index=False)
print(f"Loaded {len(inventory_df):,} inventory records")