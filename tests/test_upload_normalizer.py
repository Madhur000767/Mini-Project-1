import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

import re
import pandas as pd
from backend.services.engine_service import get_engine_service

srv = get_engine_service()

# Sample uploaded dataframe with common unnormalized columns and symbols
raw_df = pd.DataFrame([
    {'CustomerID': 'CUST_A', 'Recency': 10, 'Frequency': 8, 'Monetary': '$3,200.50'},
    {'CustomerID': 'CUST_B', 'Recency': 120, 'Frequency': 1, 'Monetary': '$45.00'},
    {'CustomerID': 'CUST_C', 'Recency': 85, 'Frequency': 12, 'Monetary': '$4,500.00'},
    {'CustomerID': 'CUST_D', 'Recency': 250, 'Frequency': 2, 'Monetary': '$150.00'},
    {'CustomerID': 'CUST_E', 'Recency': 5, 'Frequency': 25, 'Monetary': '$14,200.00'},
])

ALIAS_MAP = {
    'customer_id': ['customer_id', 'customerid', 'customer', 'cust_id', 'custid', 'id', 'client_id', 'account_id', 'user_id'],
    'recency_days': ['recency_days', 'recency', 'days_since_last_purchase', 'last_purchase_days', 'days_inactive', 'last_order_days'],
    'frequency': ['frequency', 'orders', 'total_orders', 'order_count', 'purchase_count', 'purchases', 'invoices', 'transactions'],
    'monetary_value': ['monetary_value', 'monetary', 'spend', 'total_spend', 'total_revenue', 'revenue', 'sales', 'total_sales', 'amount', 'total_amount', 'value'],
    'tenure_days': ['tenure_days', 'tenure', 'days_as_customer', 'customer_age_days'],
    'avg_order_value': ['avg_order_value', 'aov', 'average_order_value', 'avg_order_spend', 'mean_order_value'],
    'avg_units_per_order': ['avg_units_per_order', 'avg_units', 'units_per_order', 'avg_quantity', 'quantity_per_order', 'items_per_order'],
    'product_diversity': ['product_diversity', 'diversity', 'distinct_products', 'unique_products', 'unique_items', 'category_count'],
    'discount_dependency': ['discount_dependency', 'discount_rate', 'discount_share', 'promo_dependency', 'discount_pct'],
    'avg_purchase_interval_days': ['avg_purchase_interval_days', 'avg_purchase_interval', 'purchase_interval', 'order_interval', 'interval_days'],
}

def normalize_uploaded_df(df):
    clean_cols = {col: re.sub(r'[^a-z0-9_]', '', col.strip().lower().replace(' ', '_').replace('-', '_')) for col in df.columns}
    df = df.rename(columns=clean_cols)

    # Map aliases
    mapped_cols = {}
    for target, aliases in ALIAS_MAP.items():
        for col in df.columns:
            if col in aliases or col.startswith(target) or any(col.startswith(a) for a in aliases):
                mapped_cols[col] = target
                break
    df = df.rename(columns=mapped_cols)

    if 'customer_id' not in df.columns:
        df['customer_id'] = [f'CUST_{i+1}' for i in range(len(df))]
    else:
        df['customer_id'] = df['customer_id'].astype(str)

    # Clean numeric fields from string symbols ($, commas)
    numeric_targets = ['recency_days', 'frequency', 'monetary_value', 'tenure_days', 'avg_order_value', 'avg_units_per_order', 'product_diversity', 'discount_dependency', 'avg_purchase_interval_days']
    for col in numeric_targets:
        if col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.replace(r'[\$,]', '', regex=True)
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Defaults & Derivations
    if 'frequency' not in df.columns:
        df['frequency'] = 1
    df['frequency'] = df['frequency'].fillna(1).clip(lower=1).astype(int)

    if 'monetary_value' not in df.columns:
        df['monetary_value'] = 100.0
    df['monetary_value'] = df['monetary_value'].fillna(100.0).clip(lower=0.0)

    if 'recency_days' not in df.columns:
        df['recency_days'] = 30.0
    df['recency_days'] = df['recency_days'].fillna(30.0).clip(lower=0.0)

    if 'avg_order_value' not in df.columns:
        df['avg_order_value'] = (df['monetary_value'] / df['frequency']).round(2)
    df['avg_order_value'] = df['avg_order_value'].fillna(100.0)

    if 'tenure_days' not in df.columns:
        df['tenure_days'] = df['recency_days'] + (df['frequency'] * 25.0)
    df['tenure_days'] = df['tenure_days'].fillna(90.0)

    if 'avg_purchase_interval_days' not in df.columns:
        df['avg_purchase_interval_days'] = (df['tenure_days'] / df['frequency'].clip(lower=1)).clip(lower=1.0, upper=180.0).round(1)

    if 'avg_units_per_order' not in df.columns:
        df['avg_units_per_order'] = (df['avg_order_value'] / 15.0).clip(lower=1.0, upper=500.0).round(1)

    if 'product_diversity' not in df.columns:
        df['product_diversity'] = (df['frequency'] * 3).clip(lower=1, upper=50).astype(int)

    if 'discount_dependency' not in df.columns:
        df['discount_dependency'] = 0.25

    return df

norm = normalize_uploaded_df(raw_df)
print('Normalized columns:', list(norm.columns))
scored = srv.engine.predict_batch(norm, save_to_db=False)
for _, r in scored.iterrows():
    print(f"{r['customer_id']}: Spend=${r['monetary_value']:.2f}, Rec={r['recency_days']:.0f}d, Freq={r['frequency']} -> CLV=${r['predicted_clv']:.2f}, Churn={r['churn_probability']*100:.1f}%, Seg={r['customer_segment']}")
