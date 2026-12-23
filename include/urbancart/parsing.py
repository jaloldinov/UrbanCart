"""T3: parse the POS values. Every function raises ValueError for a value it can't accept."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tashkent")


def parse_sold_at(text: str) -> dt.datetime:
    """'2026-12-05 14:40:47', '05.12.2026 14:40:47' (Tashkent), '2026-12-05T09:40:47Z',
    '2026-12-05T14:40:47+05:00'  ->  timezone-aware datetime in Asia/Tashkent."""
    text = text.strip()

    # no zone
    try:
        naive = dt.datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
        return naive.replace(tzinfo=TZ)
    except ValueError:
        pass

    # eu 
    try:
        naive = dt.datetime.strptime(text, "%d.%m.%Y %H:%M:%S")
        return naive.replace(tzinfo=TZ)
    except ValueError:
        pass

    # has zone
    try:
        aware = dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S%z")
        return aware.astimezone(tz=TZ)
    except ValueError:
        pass

    raise ValueError("bad sold_at: " + text)


def business_date_of(ts: dt.datetime) -> dt.date:
    """The business day of a timestamp: it runs from 04:00 to 03:59:59 next day, Tashkent time."""
    local = ts.astimezone(TZ)
    shifted = local - dt.timedelta(hours=4)
    return shifted.date()


def parse_decimal(text: str) -> Decimal:
    """'12500' -> 12500, '0,848' -> 0.848, '-2' -> -2. Anything else -> ValueError."""
    raise NotImplementedError


def parse_qty(text: str, unit: str) -> Decimal:
    """Not 0; a whole number when unit == 'pcs'. Negative = refund."""
    raise NotImplementedError


def parse_price(text: str) -> Decimal:
    """Greater than 0."""
    raise NotImplementedError


def parse_discount(text: str) -> Decimal:
    """'' -> 0, '0.15' / '0,15' / '15%' -> 0.15. Must be >= 0 and < 1."""
    raise NotImplementedError
