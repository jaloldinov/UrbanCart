"""T1-T2: find the POS files of a business day and decide whether enough stores have arrived."""
from __future__ import annotations

import datetime as dt
from pathlib import Path
import re

FILE_REG = re.compile(r"(\w+?)(?:_v(\d+))?\.csv", re.IGNORECASE)

def list_sales_files(landing_dir, business_date: dt.date) -> dict[str, Path]:
    """T1. {store_id: path} of the files that count for this business day (DATASET.md §2)."""
    folder = Path(landing_dir) / "sales" / business_date.isoformat()

    if not folder.is_dir():
        return {}

    result = {}

    for p in folder.iterdir():
        if not p.is_file():
            continue
        m = FILE_REG.fullmatch(p.name)
        if m is None:
            continue

        if p.stat().st_size == 0:
            continue

        store = m.group(1).upper()
        version = int(m.group(2)) if m.group(2) else 1

        if store not in result or version > result[store][0]:
            result[store] = (version, p)

    return {
        store: path for store, (version, path) in result.items()
        }
    
    

def expected_stores(landing_dir, business_date: dt.date) -> list[str]:
    """T2. Sorted ids of the stores that are open on this business day (landing/stores.csv)."""
    raise NotImplementedError


def sales_ready(landing_dir, business_date: dt.date, min_share: float) -> bool:
    """T2. True when files from at least `min_share` of the expected stores have arrived."""
    raise NotImplementedError
