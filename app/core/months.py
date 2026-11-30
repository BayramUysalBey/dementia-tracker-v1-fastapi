from datetime import datetime
from zoneinfo import ZoneInfo

CLINIC_TZ = ZoneInfo("Europe/Istanbul")

def month_bounds(month: str) -> tuple[datetime, datetime]:
    """'2027-03' -> (1 March 2027 00:00, 1 April 2027 00:00), Istanbul time.

    The end is EXCLUSIVE: a record belongs to the month if start <= created_at < end.
    """
    year, month_num = map(int, month.split("-"))
    start = datetime(year, month_num, 1, tzinfo=CLINIC_TZ)
    if month_num == 12:
        end = datetime(year + 1, 1, 1, tzinfo=CLINIC_TZ)
    else:
        end = datetime(year, month_num + 1, 1, tzinfo=CLINIC_TZ)
    return start, end