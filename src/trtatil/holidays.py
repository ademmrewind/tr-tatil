"""Official public holidays in Turkey and working-day arithmetic.

Legal basis: Law No. 2429 on National Holidays and General Holidays
(Ulusal Bayram ve Genel Tatiller Hakkında Kanun), as amended. On the eve
(arife) of the two religious festivals and on 28 October, public offices
close at 13:00, so those are half days.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache

from . import astro

# Diyanet's published dates: first day of Ramazan Bayramı and Kurban Bayramı.
# These win over the astronomical computation. Add new years as they are announced.
OFFICIAL: dict[int, tuple[dt.date, dt.date]] = {
    2020: (dt.date(2020, 5, 24), dt.date(2020, 7, 31)),
    2021: (dt.date(2021, 5, 13), dt.date(2021, 7, 20)),
    2022: (dt.date(2022, 5, 2), dt.date(2022, 7, 9)),
    2023: (dt.date(2023, 4, 21), dt.date(2023, 6, 28)),
    2024: (dt.date(2024, 4, 10), dt.date(2024, 6, 16)),
    2025: (dt.date(2025, 3, 30), dt.date(2025, 6, 6)),
    2026: (dt.date(2026, 3, 20), dt.date(2026, 5, 27)),
}
# Before 2016 Diyanet used a different criterion, so earlier years are not computed.
FIRST_YEAR, LAST_YEAR = 2017, 2100


@dataclass(frozen=True)
class Holiday:
    date: dt.date
    name: str  # Turkish name
    name_en: str
    kind: str  # "national" | "religious"
    half_day: bool = False  # offices close at 13:00
    estimated: bool = False  # religious date computed, not yet in the official table

    def __str__(self) -> str:
        suffix = " (yarım gün)" if self.half_day else ""
        mark = " ~" if self.estimated else ""
        return f"{self.date.isoformat()}  {self.name}{suffix}{mark}"


FIXED = [
    (1, 1, "Yılbaşı", "New Year's Day", None),
    (4, 23, "Ulusal Egemenlik ve Çocuk Bayramı", "National Sovereignty and Children's Day", None),
    (5, 1, "Emek ve Dayanışma Günü", "Labour and Solidarity Day", 2009),
    (
        5,
        19,
        "Atatürk'ü Anma, Gençlik ve Spor Bayramı",
        "Commemoration of Atatürk, Youth and Sports Day",
        None,
    ),
    (7, 15, "Demokrasi ve Millî Birlik Günü", "Democracy and National Unity Day", 2017),
    (8, 30, "Zafer Bayramı", "Victory Day", None),
    (10, 29, "Cumhuriyet Bayramı", "Republic Day", None),
]


def _check_year(year: int) -> None:
    if not FIRST_YEAR <= year <= LAST_YEAR:
        raise ValueError(f"years from {FIRST_YEAR} to {LAST_YEAR} are supported, got {year}")


@lru_cache(maxsize=256)
def bayram_dates(year: int) -> tuple[dt.date, dt.date, bool]:
    """First days of Ramazan Bayramı and Kurban Bayramı in `year`, and
    whether they are estimates (not in the official table)."""
    _check_year(year)
    if year in OFFICIAL:
        ramazan, kurban = OFFICIAL[year]
        return ramazan, kurban, False
    ramazan = kurban = None
    for hy in astro.hijri_years_in(year):
        shawwal = astro.hijri_month_start(astro.approx_hijri_date(hy, 10, 1))
        dhulhijja = astro.hijri_month_start(astro.approx_hijri_date(hy, 12, 1))
        if shawwal.year == year:
            ramazan = shawwal
        if (dhulhijja + dt.timedelta(days=9)).year == year:
            kurban = dhulhijja + dt.timedelta(days=9)
    if ramazan is None or kurban is None:  # pragma: no cover - defensive
        raise RuntimeError(f"could not compute festival dates for {year}")
    return ramazan, kurban, True


@lru_cache(maxsize=256)
def _holidays(year: int) -> tuple[Holiday, ...]:
    _check_year(year)
    out: list[Holiday] = []
    for month, day, name, name_en, since in FIXED:
        if since is None or year >= since:
            out.append(Holiday(dt.date(year, month, day), name, name_en, "national"))
    out.append(
        Holiday(
            dt.date(year, 10, 28),
            "Cumhuriyet Bayramı Arifesi",
            "Republic Day Eve",
            "national",
            half_day=True,
        )
    )

    ramazan, kurban, estimated = bayram_dates(year)
    out.append(
        Holiday(
            ramazan - dt.timedelta(days=1),
            "Ramazan Bayramı Arifesi",
            "Eid al-Fitr Eve",
            "religious",
            True,
            estimated,
        )
    )
    for i in range(3):
        out.append(
            Holiday(
                ramazan + dt.timedelta(days=i),
                f"Ramazan Bayramı {i + 1}. Gün",
                f"Eid al-Fitr, day {i + 1}",
                "religious",
                False,
                estimated,
            )
        )
    out.append(
        Holiday(
            kurban - dt.timedelta(days=1),
            "Kurban Bayramı Arifesi",
            "Eid al-Adha Eve",
            "religious",
            True,
            estimated,
        )
    )
    for i in range(4):
        out.append(
            Holiday(
                kurban + dt.timedelta(days=i),
                f"Kurban Bayramı {i + 1}. Gün",
                f"Eid al-Adha, day {i + 1}",
                "religious",
                False,
                estimated,
            )
        )

    # Two holidays can fall on the same date (19 May 2027 is also Kurban
    # Bayramı's 4th day; 1 May 2022 was also Ramazan Bayramı arifesi). Keep one
    # entry per date: a full day beats a half day, and two full days are merged.
    by_date: dict[dt.date, Holiday] = {}
    for h in sorted(out, key=lambda h: (h.date, h.half_day, h.kind)):
        existing = by_date.get(h.date)
        if existing is None:
            by_date[h.date] = h
        elif not h.half_day and not existing.half_day:
            by_date[h.date] = Holiday(
                h.date,
                f"{existing.name} / {h.name}",
                f"{existing.name_en} / {h.name_en}",
                existing.kind,
                False,
                existing.estimated or h.estimated,
            )
    return tuple(sorted(by_date.values(), key=lambda h: h.date))


def holidays(year: int, *, include_half_days: bool = True) -> list[Holiday]:
    """All official holidays of `year`, in date order."""
    return [h for h in _holidays(year) if include_half_days or not h.half_day]


def holiday_on(day: dt.date) -> Holiday | None:
    return next((h for h in _holidays(day.year) if h.date == day), None)


def is_holiday(day: dt.date, *, count_half_days: bool = False) -> bool:
    """True on a full public holiday (and on half days if `count_half_days`)."""
    h = holiday_on(day)
    return h is not None and (count_half_days or not h.half_day)


WEEKEND = frozenset({5, 6})  # Saturday, Sunday


def working_value(day: dt.date, *, weekend: Iterable[int] = WEEKEND) -> float:
    """1 for a normal working day, 0.5 for a half day, 0 otherwise."""
    if day.weekday() in set(weekend):
        return 0.0
    h = holiday_on(day)
    if h is None:
        return 1.0
    return 0.5 if h.half_day else 0.0


def is_working_day(day: dt.date, *, weekend: Iterable[int] = WEEKEND) -> bool:
    """Half days (arife) count as working days."""
    return working_value(day, weekend=weekend) > 0


def _days(start: dt.date, end: dt.date) -> Iterator[dt.date]:
    for i in range((end - start).days + 1):
        yield start + dt.timedelta(days=i)


def working_days(
    start: dt.date, end: dt.date, *, weekend: Iterable[int] = WEEKEND, half_days: str = "half"
) -> float:
    """Working days from `start` to `end`, both inclusive.

    ``half_days``: ``"half"`` counts an arife as 0.5 (default), ``"full"`` as
    a whole day, ``"off"`` as a day off.
    """
    if half_days not in ("half", "full", "off"):
        raise ValueError('half_days must be "half", "full" or "off"')
    if end < start:
        return -working_days(end, start, weekend=weekend, half_days=half_days)
    total = 0.0
    for day in _days(start, end):
        value = working_value(day, weekend=weekend)
        if value == 0.5:
            value = {"half": 0.5, "full": 1.0, "off": 0.0}[half_days]
        total += value
    return total


def add_working_days(start: dt.date, n: int, *, weekend: Iterable[int] = WEEKEND) -> dt.date:
    """The date `n` full or half working days after `start` (before, if `n` < 0).

    Useful for deadlines: ``add_working_days(date(2026, 3, 18), 3)`` skips the
    Ramazan Bayramı days and the weekend.
    """
    step = 1 if n >= 0 else -1
    day, left = start, abs(n)
    while left:
        day += dt.timedelta(days=step)
        if is_working_day(day, weekend=weekend):
            left -= 1
    return day


def next_holiday(after: dt.date | None = None, *, include_half_days: bool = False) -> Holiday:
    """The first holiday strictly after `after` (default: today)."""
    after = after or dt.date.today()
    for year in (after.year, after.year + 1):
        for h in holidays(year, include_half_days=include_half_days):
            if h.date > after:
                return h
    raise LookupError("no upcoming holiday found")  # pragma: no cover


def long_weekends(
    year: int, *, weekend: Iterable[int] = WEEKEND, min_days: int = 3
) -> list[tuple[dt.date, dt.date]]:
    """Runs of at least `min_days` consecutive days off (weekends + holidays)."""
    runs, start = [], None
    first, last = dt.date(year, 1, 1), dt.date(year, 12, 31)
    for day in _days(first - dt.timedelta(days=3), last + dt.timedelta(days=3)):
        off = working_value(day, weekend=weekend) == 0
        if off and start is None:
            start = day
        elif not off and start is not None:
            if (day - start).days >= min_days and start.year <= year <= (
                day - dt.timedelta(days=1)
            ).year:
                runs.append((start, day - dt.timedelta(days=1)))
            start = None
    return [(a, b) for a, b in runs if a.year == year or b.year == year]
