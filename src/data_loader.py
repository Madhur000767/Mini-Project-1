"""Data loading module for RetainIQ.

Responsible for safely ingesting raw customer transaction files (CSV, Excel)
and validating basic structural expectations.
"""

import logging
import os
from pathlib import Path
from typing import Optional, Union
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Supported standard aliases for raw transaction datasets (e.g., Online Retail datasets)
COLUMN_ALIASES = {
    "invoice": ["invoice", "invoiceno", "invoice_no", "order_id", "transaction_id"],
    "stock_code": ["stockcode", "stock_code", "product_id", "item_id"],
    "description": ["description", "product_name", "item_name"],
    "quantity": ["quantity", "qty", "units"],
    "invoice_date": ["invoicedate", "invoice_date", "date", "timestamp", "transaction_date"],
    "unit_price": ["price", "unitprice", "unit_price", "item_price", "amount"],
    "customer_id": ["customer id", "customer_id", "customerid", "client_id", "user_id"],
    "country": ["country", "region", "location"]
}


class DataLoader:
    """Handles loading and preliminary validation of transaction datasets."""

    def __init__(self, raw_data_dir: Optional[Union[str, Path]] = None):
        """Initialize DataLoader with a default raw data directory.

        Args:
            raw_data_dir: Path to directory containing raw data files. Defaults to 'data/raw'.
        """
        self.raw_data_dir = Path(raw_data_dir) if raw_data_dir else Path("data/raw")

    def load_data(self, file_path: Optional[Union[str, Path]] = None, **kwargs) -> pd.DataFrame:
        """Load customer transaction records from CSV, Excel, or Parquet.

        Args:
            file_path: Absolute or relative path to the file. If None, looks for
                       the first supported file inside self.raw_data_dir.
            **kwargs: Extra arguments passed directly to the pandas reader.

        Returns:
            pd.DataFrame: Loaded raw DataFrame.

        Raises:
            FileNotFoundError: If the specified file or directory does not exist.
            ValueError: If file extension is unsupported or file is empty.
        """
        target_path = self._resolve_file_path(file_path)
        logger.info(f"Loading raw transaction dataset from: {target_path}")

        suffix = target_path.suffix.lower()
        try:
            if suffix == ".csv":
                df = pd.read_csv(target_path, low_memory=False, **kwargs)
            elif suffix in [".xlsx", ".xls"]:
                df = pd.read_excel(target_path, **kwargs)
            elif suffix == ".parquet":
                df = pd.read_parquet(target_path, **kwargs)
            else:
                raise ValueError(
                    f"Unsupported file format '{suffix}'. Supported formats: .csv, .xlsx, .xls, .parquet"
                )
        except Exception as e:
            logger.error(f"Failed to read file at {target_path}: {e}")
            raise

        if df.empty:
            raise ValueError(f"Loaded dataset from {target_path} is empty.")

        logger.info(f"Successfully loaded dataset: {df.shape[0]:,} rows and {df.shape[1]} columns.")
        return df

    def _resolve_file_path(self, file_path: Optional[Union[str, Path]]) -> Path:
        """Resolve provided file path or discover raw file in default directory."""
        if file_path is not None:
            resolved = Path(file_path)
            if not resolved.exists():
                raise FileNotFoundError(f"File not found: {resolved}")
            return resolved

        if not self.raw_data_dir.exists():
            raise FileNotFoundError(f"Raw data directory does not exist: {self.raw_data_dir.resolve()}")

        # Look for typical dataset files
        candidates = list(self.raw_data_dir.glob("*.csv")) + \
                     list(self.raw_data_dir.glob("*.xlsx")) + \
                     list(self.raw_data_dir.glob("*.parquet"))

        if not candidates:
            raise FileNotFoundError(
                f"No supported data files (.csv, .xlsx, .parquet) found in {self.raw_data_dir.resolve()}."
            )

        selected = candidates[0]
        logger.info(f"Auto-detected dataset file: {selected.name}")
        return selected

    @staticmethod
    def inspect_dataset(df: pd.DataFrame) -> dict:
        """Produce a quick health check dictionary of the loaded dataset."""
        summary = {
            "total_rows": int(len(df)),
            "total_columns": int(df.shape[1]),
            "columns": list(df.columns),
            "missing_values": df.isnull().sum().to_dict(),
            "duplicate_rows": int(df.duplicated().sum()),
            "memory_usage_mb": round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
        }
        logger.info(
            f"Dataset summary: {summary['total_rows']:,} rows, "
            f"{summary['memory_usage_mb']} MB, "
            f"{summary['duplicate_rows']:,} duplicate rows."
        )
        return summary
