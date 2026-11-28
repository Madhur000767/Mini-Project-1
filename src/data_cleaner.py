"""Data cleaning module for RetainIQ.

Cleans raw customer transaction records by handling:
- Column standardization
- Missing customer IDs
- Transaction cancellations (e.g. invoice starting with 'C')
- Non-positive quantities and prices
- Duplicated records
- Proper datetime and numeric casting
"""

import logging
from typing import Dict, Tuple, Optional
import pandas as pd
from src.data_loader import COLUMN_ALIASES

logger = logging.getLogger(__name__)


class DataCleaner:
    """Prepares and cleans raw e-commerce transaction logs."""

    def __init__(self, drop_missing_customers: bool = True, remove_cancellations: bool = True):
        """Initialize cleaning options.

        Args:
            drop_missing_customers: Whether to drop transactions missing a customer ID.
            remove_cancellations: Whether to remove cancellation transactions (Invoices with 'C').
        """
        self.drop_missing_customers = drop_missing_customers
        self.remove_cancellations = remove_cancellations
        self.cleaning_report: Dict[str, int] = {}

    def standardize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Map heterogeneous column names to standard RetainIQ names."""
        df = df.copy()
        col_map = {}
        cleaned_cols = {col: col.strip().lower().replace(" ", "_") for col in df.columns}

        for orig_col, cleaned in cleaned_cols.items():
            for target_col, aliases in COLUMN_ALIASES.items():
                if cleaned in [a.replace(" ", "_") for a in aliases]:
                    col_map[orig_col] = target_col
                    break

        df.rename(columns=col_map, inplace=True)
        logger.info(f"Standardized columns to: {list(df.columns)}")
        return df

    def clean(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
        """Execute full cleaning pipeline on the provided transaction DataFrame.

        Args:
            df: Raw transaction dataframe.

        Returns:
            Tuple[pd.DataFrame, Dict[str, int]]: Cleaned dataframe and audit report.
        """
        logger.info("Starting data cleaning pipeline...")
        initial_rows = len(df)
        self.cleaning_report["initial_rows"] = initial_rows

        # 1. Standardize column names
        df_clean = self.standardize_column_names(df)

        required_cols = ["customer_id", "invoice", "invoice_date", "quantity", "unit_price"]
        missing_required = [c for c in required_cols if c not in df_clean.columns]
        if missing_required:
            raise KeyError(
                f"Missing required columns after mapping: {missing_required}. "
                f"Available columns: {list(df_clean.columns)}"
            )

        # 2. Remove duplicate rows
        duplicates = df_clean.duplicated().sum()
        df_clean = df_clean.drop_duplicates()
        self.cleaning_report["duplicate_rows_removed"] = int(duplicates)
        logger.info(f"Removed {duplicates:,} exact duplicate rows.")

        # 3. Handle missing customer IDs
        missing_cust = df_clean["customer_id"].isnull().sum()
        self.cleaning_report["missing_customer_ids"] = int(missing_cust)
        if self.drop_missing_customers:
            df_clean = df_clean.dropna(subset=["customer_id"])
            logger.info(f"Dropped {missing_cust:,} records with missing customer IDs.")

        # 4. Standardize customer_id format (e.g. convert 12345.0 float to '12345')
        df_clean["customer_id"] = (
            df_clean["customer_id"]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .str.strip()
        )

        # 5. Handle cancellations (Invoice starts with 'C')
        df_clean["invoice"] = df_clean["invoice"].astype(str).str.strip()
        cancellations = df_clean["invoice"].str.startswith("C", na=False)
        self.cleaning_report["cancellation_rows"] = int(cancellations.sum())
        if self.remove_cancellations:
            df_clean = df_clean[~cancellations]
            logger.info(f"Filtered out {self.cleaning_report['cancellation_rows']:,} cancellation rows.")

        # 6. Parse and cast numeric columns
        df_clean["quantity"] = pd.to_numeric(df_clean["quantity"], errors="coerce")
        df_clean["unit_price"] = pd.to_numeric(df_clean["unit_price"], errors="coerce")

        # 7. Remove non-positive quantities and prices
        invalid_quantities = (df_clean["quantity"] <= 0).sum()
        invalid_prices = (df_clean["unit_price"] <= 0).sum()
        self.cleaning_report["non_positive_quantity_rows"] = int(invalid_quantities)
        self.cleaning_report["non_positive_price_rows"] = int(invalid_prices)

        df_clean = df_clean[(df_clean["quantity"] > 0) & (df_clean["unit_price"] > 0)]
        logger.info(
            f"Filtered non-positive transactions: {invalid_quantities:,} invalid quantities, "
            f"{invalid_prices:,} invalid prices."
        )

        # 8. Convert invoice_date to datetime
        df_clean["invoice_date"] = pd.to_datetime(df_clean["invoice_date"], errors="coerce")
        invalid_dates = df_clean["invoice_date"].isnull().sum()
        if invalid_dates > 0:
            df_clean = df_clean.dropna(subset=["invoice_date"])
            logger.warning(f"Dropped {invalid_dates:,} rows with unparseable timestamps.")

        # 9. Compute line total amount
        df_clean["total_amount"] = df_clean["quantity"] * df_clean["unit_price"]

        final_rows = len(df_clean)
        self.cleaning_report["final_rows"] = final_rows
        self.cleaning_report["retained_percentage"] = round((final_rows / max(initial_rows, 1)) * 100, 2)

        logger.info(
            f"Cleaning completed: {final_rows:,} rows retained "
            f"({self.cleaning_report['retained_percentage']}% of raw data)."
        )
        return df_clean, self.cleaning_report
