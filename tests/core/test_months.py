from datetime import datetime
from app.core.months import month_bounds, CLINIC_TZ


def test_month_bounds_normal_month():
    start, end = month_bounds("2027-03")
    assert start == datetime(2027, 3, 1, 0, 0, tzinfo=CLINIC_TZ)
    assert end == datetime(2027, 4, 1, 0, 0, tzinfo=CLINIC_TZ)


def test_month_bounds_december_rolls_over_to_next_year():
    start, end = month_bounds("2026-12")
    assert start == datetime(2026, 12, 1, 0, 0, tzinfo=CLINIC_TZ)
    assert end == datetime(2027, 1, 1, 0, 0, tzinfo=CLINIC_TZ)