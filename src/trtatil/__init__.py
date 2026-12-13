"""trtatil: Turkish public holidays (including the Hijri-based festivals) and working days.

>>> from datetime import date
>>> import trtatil
>>> trtatil.is_holiday(date(2026, 5, 27))
True
>>> trtatil.working_days(date(2026, 5, 1), date(2026, 5, 31))
15.5
"""

from .holidays import (
    OFFICIAL,
    Holiday,
    add_working_days,
    bayram_dates,
    holiday_on,
    holidays,
    is_holiday,
    is_working_day,
    long_weekends,
    next_holiday,
    working_days,
    working_value,
)
from .ics import to_ics

__version__ = "0.1.0"

__all__ = [
    "OFFICIAL",
    "Holiday",
    "add_working_days",
    "bayram_dates",
    "holiday_on",
    "holidays",
    "is_holiday",
    "is_working_day",
    "long_weekends",
    "next_holiday",
    "to_ics",
    "working_days",
    "working_value",
]
