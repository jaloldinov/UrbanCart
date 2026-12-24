"""T7: the daily report that operations reads every morning."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


def build_report(conn, business_date: dt.date, expected: list[str], files: dict) -> dict:
    """T7. The report dict of DATASET.md §5."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT store_id
            FROM urbancart.load_audit
            WHERE business_date = %s
            ORDER BY store_id
            """,
            (business_date,),
        )
        loaded = []
        for (store_id,) in cur.fetchall():
            loaded.append(store_id)

        cur.execute(
            """
            SELECT 
                COALESCE(SUM(rows_loaded), 0),
                COALESCE(SUM(rows_rejected), 0),
                COALESCE(SUM(duplicates), 0)
            FROM urbancart.load_audit
            WHERE business_date = %s
            """,
            (business_date,),
        )
        rows_loaded, rows_rejected, duplicates = cur.fetchone()

        cur.execute(
            """
            SELECT reason, COUNT(*)
            FROM urbancart.rejects
            WHERE business_date = %s
            GROUP by reason
            ORDER BY reason
            """,
            (business_date,),
        )

        rejects_by_reason = {}
        for reason, count in cur.fetchall():
            rejects_by_reason[reason] = int(count)

        cur.execute(
            """
            SELECT
                COALESCE(SUM(net_amount), 0)
            FROM urbancart.daily_store_sales
            WHERE business_date = %s
            """,
            (business_date,),
        )
        net = cur.fetchone()[0]
    conn.commit()

    missing = []
    for store_id in expected:
        if store_id not in loaded:
            missing.append(store_id)

    ignored = []
    for store_id in files:
        if store_id not in expected:
            ignored.append(files[store_id].name)

    
    report = {
        "business_date": business_date.isoformat(),
        "expected_stores": sorted(expected),
        "loaded_stores": sorted(loaded),
        "missing_stores": sorted(missing),
        "ignored_files": sorted(ignored),
        "rows_loaded": int(rows_loaded),
        "rows_rejected": int(rows_rejected),
        "duplicates": int(duplicates),
        "rejects_by_reason": rejects_by_reason,
        "net_amount": str(Decimal(net).quantize(Decimal("0.01"))),
    }

    return report
