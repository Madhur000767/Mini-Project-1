"""Dataset acquisition script for RetainIQ.

Provides automated download and manual instructions for the publicly available
UCI 'Online Retail' dataset.
"""

import logging
import os
from pathlib import Path
import urllib.request
import zipfile

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("DatasetDownloader")

UCI_ONLINE_RETAIL_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"


def download_uci_online_retail(dest_dir: str = "data/raw") -> Path:
    """Download and extract the UCI Online Retail dataset into data/raw/.

    Args:
        dest_dir: Target directory path.

    Returns:
        Path: Path to the extracted dataset file.
    """
    raw_dir = Path(dest_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)

    zip_dest = raw_dir / "online_retail.zip"
    extracted_target = raw_dir / "Online Retail.xlsx"

    if extracted_target.exists():
        logger.info(f"Dataset already exists at: {extracted_target.resolve()}")
        return extracted_target

    logger.info(f"Downloading UCI Online Retail dataset from {UCI_ONLINE_RETAIL_URL}...")
    try:
        # Download with a standard user-agent header
        req = urllib.request.Request(
            UCI_ONLINE_RETAIL_URL,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req) as response, open(zip_dest, "wb") as out_file:
            out_file.write(response.read())

        logger.info("Download complete. Extracting zip archive...")
        with zipfile.ZipFile(zip_dest, "r") as zip_ref:
            zip_ref.extractall(raw_dir)

        # Cleanup zip file
        if zip_dest.exists():
            zip_dest.unlink()

        logger.info(f"Dataset successfully extracted to: {extracted_target.resolve()}")
        return extracted_target

    except Exception as e:
        logger.error(
            f"Automated download failed ({e}).\n"
            "You can manually download the dataset from:\n"
            "1. UCI Machine Learning Repository: https://archive.ics.uci.edu/dataset/352/online+retail\n"
            "2. Kaggle Online Retail Dataset: https://www.kaggle.com/datasets/carrie1/ecommerce-data\n"
            f"And place the downloaded file ('Online Retail.xlsx' or 'data.csv') inside: {raw_dir.resolve()}"
        )
        raise


if __name__ == "__main__":
    download_uci_online_retail()
