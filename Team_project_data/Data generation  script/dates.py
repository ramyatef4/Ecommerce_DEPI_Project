"""Date standardization. Every date column goes through normalize_date() -> 'YYYY-MM-DD' or None.

Supported inputs (slash/dash/dot dates are DAY-FIRST, i.e. 03/04/2025 means 3 April 2025):
  2025-01-19 | 19/01/2025 | 19-01-2025 | 19.01.2025 | 2025/01/19 | 19 January 2025 | Jan 19, 2025 | 19-Jan-25 | 20250119
"""
from datetime import datetime

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d",
                "%d %B %Y", "%b %d, %Y", "%d-%b-%y", "%Y%m%d"]


def normalize_date(value):
    """Return an ISO date string, or None when empty/unparseable (send those rows to the rejected report)."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in ("nan", "nat", "none"):
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None
