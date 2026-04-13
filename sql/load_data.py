import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta

SERVER = 'SRIKAR\\PROJECT'
DATABASE = 'RetailDB'  # make sure this DB exists

engine = create_engine(
    'mssql+pyodbc://sa:111211@SRIKAR\\PROJECT/RetailDB?driver=ODBC+Driver+17+for+SQL+Server',
    fast_executemany=True
)


df = pd.read_csv('../data/cleaned/retail_clean.csv', parse_dates=['InvoiceDate'])
print(f"Loaded {len(df):,} rows")

# Step 1: Load dim_date
print("Loading dim_date...")

all_dates = pd.date_range(start=df['InvoiceDate'].min().date(), 
                           end=df['InvoiceDate'].max().date(), 
                           freq='D')

date_records = []
for d in all_dates:
    date_records.append({
        'date_id':     int(d.strftime('%Y%m%d')),
        'full_date':   d.date(),
        'day_of_week': d.strftime('%A'),
        'day_num':     d.isoweekday(),
        'week_num':    d.isocalendar()[1],
        'month_num':   d.month,
        'month_name':  d.strftime('%B'),
        'quarter_num': (d.month - 1) // 3 + 1,
        'year_num':    d.year,
        'is_weekend':  1 if d.isoweekday() >= 6 else 0
    })

dim_date_df = pd.DataFrame(date_records)
dim_date_df.to_sql('dim_date', engine, if_exists='append', index=False)
print(f"  Loaded {len(dim_date_df)} date rows")


# Step 2: Load dim_product
print("Loading dim_product...")

products = (df.groupby('StockCode')
              .agg(
                  description=('Description', lambda x: x.mode()[0]),
                  unit_price_avg=('UnitPrice', 'mean')
              )
              .reset_index())
products.columns = ['stock_code', 'description', 'unit_price_avg']
products['unit_price_avg'] = products['unit_price_avg'].round(2)
products['category'] = None

products.to_sql('dim_product', engine, if_exists='append', index=False)
print(f"  Loaded {len(products)} products")




# Step 3: Load dim_customer
print("Loading dim_customer...")

customers = (df.groupby('CustomerID')
               .agg(
                   country=('Country', lambda x: x.mode()[0]),
                   first_purchase=('InvoiceDate', 'min')
               )
               .reset_index())
customers.columns = ['customer_id', 'country', 'first_purchase']
customers['first_purchase'] = pd.to_datetime(customers['first_purchase']).dt.date
customers['total_orders'] = None

customers.to_sql('dim_customer', engine, if_exists='append', index=False)
print(f"  Loaded {len(customers)} customers")

# Step 4: Load fact_sales
print("Loading fact_sales...")

# We need to look up product_id from dim_product
product_lookup = pd.read_sql("SELECT product_id, stock_code FROM dim_product", engine)
product_lookup = dict(zip(product_lookup['stock_code'], product_lookup['product_id']))

fact = df.copy()
fact['date_id'] = fact['InvoiceDate'].dt.strftime('%Y%m%d').astype(int)
fact['product_id'] = fact['StockCode'].map(product_lookup)

fact_sales = fact[['InvoiceNo', 'date_id', 'product_id', 'CustomerID', 
                    'Quantity', 'UnitPrice', 'Revenue']].copy()
fact_sales.columns = ['invoice_no', 'date_id', 'product_id', 'customer_id', 
                       'quantity', 'unit_price', 'revenue']
fact_sales = fact_sales.dropna(subset=['product_id'])

fact_sales.to_sql('fact_sales', engine, if_exists='append', index=False)
print(f"  Loaded {len(fact_sales):,} sales rows")
