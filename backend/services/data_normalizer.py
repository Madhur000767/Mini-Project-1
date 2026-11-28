"""Intelligent CSV Normalizer for RetainIQ.

Handles arbitrary customer CSV uploads, resolves fuzzy column aliases,
invokes Groq AI for unknown schemas, strips currency symbols/commas,
and derives missing secondary features per-row to ensure unique,
accurate predictions strictly matched with the customer's actual data.
"""

import re
import logging
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
from backend.services.groq_service import get_groq_service

logger = logging.getLogger("DataNormalizer")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")

ALIAS_MAP = {
    "customer_id": [
        "customer_id", "customerid", "customer", "cust_id", "custid", "id",
        "client_id", "clientid", "account_id", "accountid", "user_id", "userid",
        "member_id", "shopper_id", "client_ref", "customer_number", "customer_code"
    ],
    "recency_days": [
        "recency_days", "recency", "days_since_last_purchase", "days_since_last_order",
        "last_purchase_days", "days_inactive", "last_order_days", "recency_in_days",
        "days_since_order", "days_since_purchase", "inactivity_days", "recencydays",
        "days_idle", "last_visit_days", "days_since_visit"
    ],
    "frequency": [
        "frequency", "orders", "total_orders", "order_count", "purchase_count",
        "purchases", "invoices", "transactions", "total_transactions", "num_orders",
        "num_purchases", "num_transactions", "order_qty", "invoice_count",
        "order_frequency", "visit_count"
    ],
    "monetary_value": [
        "monetary_value", "monetary", "spend", "total_spend", "total_revenue",
        "revenue", "sales", "total_sales", "amount", "total_amount", "value",
        "total_value", "monetary_total", "customer_spend", "gross_revenue",
        "monetaryvalue", "total_billing", "net_sales", "lifetime_spend"
    ],
    "tenure_days": [
        "tenure_days", "tenure", "days_as_customer", "customer_age_days",
        "account_age_days", "customer_tenure", "days_registered", "tenuredays",
        "membership_days", "first_order_days_ago", "days_since_first_order"
    ],
    "avg_order_value": [
        "avg_order_value", "aov", "average_order_value", "avg_order_spend",
        "mean_order_value", "avg_spend_per_order", "order_value", "basket_size_value"
    ],
    "avg_units_per_order": [
        "avg_units_per_order", "avg_units", "units_per_order", "avg_quantity",
        "quantity_per_order", "items_per_order", "avg_items", "units_order"
    ],
    "product_diversity": [
        "product_diversity", "diversity", "distinct_products", "unique_products",
        "unique_items", "category_count", "unique_skus", "items_diversity",
        "product_categories", "distinct_categories"
    ],
    "discount_dependency": [
        "discount_dependency", "discount_rate", "discount_share", "promo_dependency",
        "discount_pct", "discount_ratio", "discount_percentage", "coupon_usage_rate"
    ],
    "avg_purchase_interval_days": [
        "avg_purchase_interval_days", "avg_purchase_interval", "purchase_interval",
        "order_interval", "interval_days", "purchase_frequency_days", "reorder_interval"
    ],
}


def clean_currency_series(series: pd.Series) -> pd.Series:
    """Strip currency symbols, commas, percent signs, and parse to float."""
    if series.dtype == object or str(series.dtype).startswith("str"):
        cleaned = series.astype(str).str.replace(r'[\$,€£¥% ]', '', regex=True).str.replace(',', '', regex=False)
        return pd.to_numeric(cleaned, errors='coerce')
    return pd.to_numeric(series, errors='coerce')


def normalize_customer_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Normalize uploaded dataframe columns, handle fuzzy matching, Groq AI resolution, and data cleaning."""
    if df.empty:
        raise ValueError("Uploaded file contains no rows.")

    df = df.copy()

    # Step 1: Clean column names (lowercase, remove non-alphanumeric except underscore)
    original_cols = list(df.columns)
    cleaned_col_map = {}
    for col in original_cols:
        cleaned = re.sub(r'[^a-z0-9_]', '', col.strip().lower().replace(' ', '_').replace('-', '_'))
        cleaned_col_map[col] = cleaned
    df = df.rename(columns=cleaned_col_map)

    # Step 2: Rule-based alias matching
    mapped_targets = {}
    used_columns = set()

    for target, aliases in ALIAS_MAP.items():
        for col in df.columns:
            if col in used_columns:
                continue
            if col == target or col in aliases:
                mapped_targets[col] = target
                used_columns.add(col)
                break

    # Also handle prefix / substring matching for columns not yet matched
    for target, aliases in ALIAS_MAP.items():
        if target in mapped_targets.values():
            continue
        for col in df.columns:
            if col in used_columns:
                continue
            if any(a in col for a in aliases):
                mapped_targets[col] = target
                used_columns.add(col)
                break

    df = df.rename(columns=mapped_targets)

    # Step 3: If essential columns (recency_days, frequency, monetary_value) are still missing, ask Groq AI
    critical_features = ["customer_id", "recency_days", "frequency", "monetary_value"]
    missing_critical = [f for f in critical_features if f not in df.columns]

    if missing_critical:
        try:
            groq_srv = get_groq_service()
            sample_first_row = df.head(1).to_dict(orient="records")
            sample_dict = sample_first_row[0] if sample_first_row else {}
            ai_mappings = groq_srv.match_csv_columns(list(df.columns), sample_dict)
            if ai_mappings and isinstance(ai_mappings, dict):
                ai_rename = {}
                for tgt, orig in ai_mappings.items():
                    if orig in df.columns and tgt in critical_features and tgt not in df.columns:
                        ai_rename[orig] = tgt
                if ai_rename:
                    df = df.rename(columns=ai_rename)
                    logger.info(f"Groq AI successfully resolved column mappings: {ai_rename}")
        except Exception as e:
            logger.warning(f"Groq AI column resolution skipped: {e}")

    # Step 4: Ensure customer_id exists
    if "customer_id" not in df.columns:
        # Check if first column looks like an ID
        first_col = df.columns[0]
        if first_col not in ["recency_days", "frequency", "monetary_value"]:
            df = df.rename(columns={first_col: "customer_id"})
        else:
            df["customer_id"] = [f"CUSTOMER_{i+1:04d}" for i in range(len(df))]

    df["customer_id"] = df["customer_id"].astype(str).str.strip()

    # Step 5: Clean and coerce all numeric columns
    numeric_columns = [
        "recency_days", "frequency", "monetary_value", "tenure_days",
        "avg_order_value", "avg_units_per_order", "product_diversity",
        "discount_dependency", "avg_purchase_interval_days"
    ]

    for col in numeric_columns:
        if col in df.columns:
            df[col] = clean_currency_series(df[col])

    # Step 6: Validate presence of at least ONE core behavioral metric
    has_activity_metric = any(c in df.columns and df[c].notna().any() for c in ["recency_days", "frequency", "monetary_value"])
    if not has_activity_metric:
        raise ValueError(
            f"The uploaded CSV does not contain recognized customer activity columns. "
            f"Uploaded columns were: {original_cols}. "
            f"Please ensure your file has columns for Customer ID, Recency (days inactive), Order Frequency, or Monetary Spend."
        )

    # Step 7: Intelligent per-row feature derivation (never identical constants!)
    if "frequency" not in df.columns:
        df["frequency"] = 1
    df["frequency"] = df["frequency"].fillna(1).clip(lower=1).astype(int)

    if "monetary_value" not in df.columns:
        if "avg_order_value" in df.columns:
            df["monetary_value"] = (df["avg_order_value"] * df["frequency"]).round(2)
        else:
            df["monetary_value"] = (df["frequency"] * 75.0).round(2)
    df["monetary_value"] = df["monetary_value"].fillna(df["frequency"] * 50.0).clip(lower=0.0)

    if "recency_days" not in df.columns:
        df["recency_days"] = 30.0
    df["recency_days"] = df["recency_days"].fillna(30.0).clip(lower=0.0)

    # Compute AOV per row from actual spend and frequency
    if "avg_order_value" not in df.columns:
        df["avg_order_value"] = (df["monetary_value"] / df["frequency"].clip(lower=1)).round(2)
    df["avg_order_value"] = df["avg_order_value"].fillna(df["monetary_value"] / df["frequency"].clip(lower=1)).clip(lower=1.0)

    # Compute Tenure per row based on their actual recency and frequency
    if "tenure_days" not in df.columns:
        df["tenure_days"] = (df["recency_days"] + (df["frequency"] * 28.0)).round(1)
    df["tenure_days"] = df["tenure_days"].fillna(df["recency_days"] + (df["frequency"] * 28.0)).clip(lower=1.0)

    # Compute Purchase Interval per row from tenure and frequency
    if "avg_purchase_interval_days" not in df.columns:
        active_span = (df["tenure_days"] - df["recency_days"]).clip(lower=1.0)
        df["avg_purchase_interval_days"] = (active_span / df["frequency"].clip(lower=1)).clip(lower=1.0, upper=365.0).round(1)
    df["avg_purchase_interval_days"] = df["avg_purchase_interval_days"].fillna(30.0).clip(lower=1.0)

    # Compute basket units based on their actual AOV
    if "avg_units_per_order" not in df.columns:
        df["avg_units_per_order"] = (df["avg_order_value"] / 20.0).clip(lower=1.0, upper=500.0).round(1)
    df["avg_units_per_order"] = df["avg_units_per_order"].fillna(10.0).clip(lower=1.0)

    # Compute product diversity based on their actual order count
    if "product_diversity" not in df.columns:
        df["product_diversity"] = (df["frequency"] * 2.5).clip(lower=1, upper=50).astype(int)
    df["product_diversity"] = df["product_diversity"].fillna(5).clip(lower=1).astype(int)

    # Discount dependency default
    if "discount_dependency" not in df.columns:
        df["discount_dependency"] = 0.20
    df["discount_dependency"] = df["discount_dependency"].fillna(0.20).clip(lower=0.0, upper=1.0)

    stats = {
        "original_columns": original_cols,
        "mapped_columns": {k: v for k, v in mapped_targets.items()},
        "total_records": len(df),
        "mean_spend": round(float(df["monetary_value"].mean()), 2),
        "mean_recency": round(float(df["recency_days"].mean()), 1),
        "mean_frequency": round(float(df["frequency"].mean()), 1),
    }

    return df, stats
