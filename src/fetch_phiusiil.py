"""Download and validate the UCI PhiUSIIL Phishing URL Dataset (#967)."""

from __future__ import annotations

import argparse
import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

from src.config import DATA_DIR, PHIUSIIL_DATA_PATH

PHIUSIIL_ZIP_URL = (
    "https://archive.ics.uci.edu/static/public/967/"
    "phiusiil+phishing+url+dataset.zip"
)


def fetch_phiusiil(dest: Path = PHIUSIIL_DATA_PATH, force: bool = False) -> Path:
    """Fetch PhiUSIIL CSV from UCI Machine Learning Repository if missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        print(f"Found existing PhiUSIIL dataset at {dest}")
        return dest

    print(f"Downloading PhiUSIIL dataset from {PHIUSIIL_ZIP_URL} ...")
    resp = requests.get(
        PHIUSIIL_ZIP_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; academic-research-fetch/1.0)"},
        timeout=120,
    )
    resp.raise_for_status()
    payload = resp.content

    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        csv_members = [name for name in zf.namelist() if name.lower().endswith(".csv")]
        if not csv_members:
            raise RuntimeError("No CSV file found inside PhiUSIIL archive.")
        target_member = csv_members[0]
        dest.write_bytes(zf.read(target_member))

    df = pd.read_csv(dest, usecols=["URL", "Domain", "label"])
    print(f"Saved {len(df):,} rows to {dest}; label counts: {df['label'].value_counts().to_dict()}")
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download UCI PhiUSIIL dataset")
    parser.add_argument("--force", action="store_true", help="Re-download even if present")
    args = parser.parse_args()
    fetch_phiusiil(force=args.force)
