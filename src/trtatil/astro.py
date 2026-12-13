"""Hijri month starts as used in Turkey, computed astronomically.

Since 2016, the Presidency of Religious Affairs (Diyanet) follows the
International Hijri Calendar Union Congress (Istanbul, 2016) criterion:

* A new month begins the day after the first evening on which, **somewhere
  on Earth before 24:00 UTC**, the Moon at sunset is at least **5° above the
  horizon** and at least **8° from the Sun** (elongation).
* If that only happens later, but it happens on **mainland America**, the
  month still begins the next day provided the conjunction (new moon) came
  before dawn in New Zealand.

This module implements that rule with low-precision solar and lunar
positions (Meeus, *Astronomical Algorithms*), the new-moon series from the
same book, and a global grid of sunset points. It reproduces every month
start Diyanet published for 2020–2026 (21 of 21, see the tests). Dates
outside the official table are still estimates: a borderline month can come
out one day off.
"""

from __future__ import annotations

import datetime as dt
import math
from functools import lru_cache

D2R = math.pi / 180
J2000 = 2451545.0
DELTA_T_DAYS = 69 / 86400  # TT - UTC, close enough for this century

# --------------------------------------------------------------- time


def to_jd(t: dt.datetime) -> float:
    return J2000 + (t - dt.datetime(2000, 1, 1, 12)).total_seconds() / 86400


def from_jd(jd: float) -> dt.datetime:
    return dt.datetime(2000, 1, 1, 12) + dt.timedelta(days=jd - J2000)


def gmst(jd: float) -> float:
    return ((280.46061837 + 360.98564736629 * (jd - J2000)) % 360) * D2R


# ------------------------------------------------------------ new moon


def new_moon_jd(k: int) -> float:
    """Julian date (UTC) of the k-th new moon after 6 Jan 2000 (Meeus ch. 49)."""
    T = k / 1236.85
    jde = (
        2451550.09766
        + 29.530588861 * k
        + 0.00015437 * T**2
        - 0.000000150 * T**3
        + 0.00000000073 * T**4
    )
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    M = math.radians((2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3) % 360)
    Mp = math.radians((201.5643 + 385.81693528 * k + 0.0107582 * T**2 + 0.00001238 * T**3) % 360)
    F = math.radians((160.7108 + 390.67050284 * k - 0.0016118 * T**2 - 0.00000227 * T**3) % 360)
    Om = math.radians((124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3) % 360)
    s = math.sin
    corr = (
        -0.40720 * s(Mp) + 0.17241 * E * s(M) + 0.01608 * s(2 * Mp) + 0.01039 * s(2 * F)
        + 0.00739 * E * s(Mp - M) - 0.00514 * E * s(Mp + M) + 0.00208 * E * E * s(2 * M)
        - 0.00111 * s(Mp - 2 * F) - 0.00057 * s(Mp + 2 * F) + 0.00056 * E * s(2 * Mp + M)
        - 0.00042 * s(3 * Mp) + 0.00042 * E * s(M + 2 * F) + 0.00038 * E * s(M - 2 * F)
        - 0.00024 * E * s(2 * Mp - M) - 0.00017 * s(Om) - 0.00007 * s(Mp + 2 * M)
        + 0.00004 * s(2 * Mp - 2 * F) + 0.00004 * s(3 * M) + 0.00003 * s(Mp + M - 2 * F)
        + 0.00003 * s(2 * Mp + 2 * F) - 0.00003 * s(Mp + M + 2 * F) + 0.00003 * s(Mp - M + 2 * F)
        - 0.00002 * s(Mp - M - 2 * F) - 0.00002 * s(3 * Mp + M) + 0.00002 * s(4 * Mp)
    )  # fmt: skip
    planetary = [
        (0.000325, 299.77 + 0.107408 * k - 0.009173 * T**2), (0.000165, 251.88 + 0.016321 * k),
        (0.000164, 251.83 + 26.651886 * k), (0.000126, 349.42 + 36.412478 * k),
        (0.000110, 84.66 + 18.206239 * k), (0.000062, 141.74 + 53.303771 * k),
        (0.000060, 207.14 + 2.453732 * k), (0.000056, 154.84 + 7.306860 * k),
        (0.000047, 34.52 + 27.261239 * k), (0.000042, 207.19 + 0.121824 * k),
        (0.000040, 291.34 + 1.844379 * k), (0.000037, 161.72 + 24.198154 * k),
        (0.000035, 239.56 + 25.513099 * k), (0.000023, 331.55 + 3.592518 * k),
    ]  # fmt: skip
    extra = sum(c * math.sin(math.radians(a % 360)) for c, a in planetary)
    return jde + corr + extra - DELTA_T_DAYS


# ------------------------------------------------------- sun and moon


def sun_longitude(jd: float) -> float:
    T = (jd - J2000) / 36525
    L0 = (280.46646 + 36000.76983 * T) % 360
    M = (357.52911 + 35999.05029 * T) % 360
    C = (
        (1.914602 - 0.004817 * T) * math.sin(M * D2R)
        + 0.019993 * math.sin(2 * M * D2R)
        + 0.000289 * math.sin(3 * M * D2R)
    )
    return L0 + C - 0.00569 - 0.00478 * math.sin((125.04 - 1934.136 * T) * D2R)


def moon_position(jd: float) -> tuple[float, float]:
    """Geocentric ecliptic longitude and latitude in degrees (main terms of Meeus ch. 47)."""
    T = (jd - J2000) / 36525
    Lp = 218.3164477 + 481267.88123421 * T
    D = 297.8501921 + 445267.1114034 * T
    M = 357.5291092 + 35999.0502909 * T
    Mp = 134.9633964 + 477198.8675055 * T
    F = 93.2720950 + 483202.0175233 * T

    def s(x: float) -> float:
        return math.sin(x * D2R)

    lon = (
        Lp + 6.288774 * s(Mp) + 1.274027 * s(2 * D - Mp) + 0.658314 * s(2 * D) + 0.213618 * s(2 * Mp)
        - 0.185116 * s(M) - 0.114332 * s(2 * F) + 0.058793 * s(2 * D - 2 * Mp) + 0.057066 * s(2 * D - M - Mp)
        + 0.053322 * s(2 * D + Mp) + 0.045758 * s(2 * D - M) - 0.040923 * s(M - Mp) - 0.034720 * s(D)
        - 0.030383 * s(M + Mp) + 0.015327 * s(2 * D - 2 * F) - 0.012528 * s(Mp + 2 * F) + 0.010980 * s(Mp - 2 * F)
        + 0.010675 * s(4 * D - Mp) + 0.010034 * s(3 * Mp) + 0.008548 * s(4 * D - 2 * Mp)
        - 0.007888 * s(2 * D + M - Mp) - 0.006766 * s(2 * D + M)
    )  # fmt: skip
    lat = (
        5.128122 * s(F) + 0.280602 * s(Mp + F) + 0.277693 * s(Mp - F) + 0.173237 * s(2 * D - F)
        + 0.055413 * s(2 * D - Mp + F) + 0.046271 * s(2 * D - Mp - F) + 0.032573 * s(2 * D + F)
        + 0.017198 * s(2 * Mp + F) + 0.009266 * s(2 * D + Mp - F) + 0.008822 * s(2 * Mp - F)
    )  # fmt: skip
    return lon % 360, lat


def to_equatorial(lon: float, lat: float, jd: float) -> tuple[float, float]:
    T = (jd - J2000) / 36525
    eps = (23.439291 - 0.0130042 * T) * D2R
    lam, beta = lon * D2R, lat * D2R
    ra = math.atan2(math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps), math.cos(lam))
    dec = math.asin(math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam))
    return ra, dec


def altitude(ra: float, dec: float, jd: float, lat: float, lon: float) -> float:
    H = gmst(jd) + lon * D2R - ra
    return (
        math.asin(
            math.sin(lat * D2R) * math.sin(dec) + math.cos(lat * D2R) * math.cos(dec) * math.cos(H)
        )
        / D2R
    )


def sunset_jd(date: dt.date, lat: float, lon: float) -> float | None:
    """UTC Julian date of sunset on the local `date` (None in polar day/night)."""
    t = to_jd(dt.datetime(date.year, date.month, date.day)) + 0.5 - lon / 360 + 0.25
    for _ in range(6):
        ra, dec = to_equatorial(sun_longitude(t), 0, t)
        cos_h = (math.sin(-0.833 * D2R) - math.sin(lat * D2R) * math.sin(dec)) / (
            math.cos(lat * D2R) * math.cos(dec)
        )
        if abs(cos_h) > 1:
            return None
        h0 = math.acos(cos_h) / D2R
        h_now = (gmst(t) / D2R + lon - ra / D2R) % 360
        if h_now > 180:
            h_now -= 360
        t += (h0 - h_now) / 360.98564736629
    return t


def crescent_criterion(jd: float, lat: float, lon: float, conjunction: float) -> bool:
    """Elongation ≥ 8° and topocentric altitude ≥ 5° at time `jd`."""
    if jd < conjunction:
        return False
    sun_lon = sun_longitude(jd)
    moon_lon, moon_lat = moon_position(jd)
    elongation = math.acos(math.cos(moon_lat * D2R) * math.cos((moon_lon - sun_lon) * D2R)) / D2R
    ra, dec = to_equatorial(moon_lon, moon_lat, jd)
    alt = altitude(ra, dec, jd, lat, lon)
    alt -= 0.95 * math.cos(alt * D2R)  # lunar parallax: topocentric altitude
    return elongation >= 8 and alt >= 5


def in_mainland_america(lat: float, lon: float) -> bool:
    boxes = (
        (55, 72, -168, -130),  # Alaska
        (30, 72, -125, -52),  # Canada, contiguous US, northern Mexico
        (15, 30, -117, -80),  # Mexico
        (7, 18, -92, -77),  # Central America
        (-56, 12, -82, -34),  # South America
    )
    return any(a <= lat <= b and c <= lon <= d for a, b, c, d in boxes)


LATS = range(-60, 61, 4)
LONS = range(-180, 180, 3)


@lru_cache(maxsize=512)
def month_start_after(conjunction: float) -> dt.date:
    """First day of the Hijri month that follows the conjunction at `conjunction` (JD, UTC)."""
    conj_day = from_jd(conjunction).date()
    for day in (conj_day, conj_day + dt.timedelta(days=1)):
        midnight = to_jd(dt.datetime(day.year, day.month, day.day)) + 1.0
        america = False
        for lat in LATS:
            for lon in LONS:
                for local in (day - dt.timedelta(days=1), day, day + dt.timedelta(days=1)):
                    t = sunset_jd(local, lat, lon)
                    if t is None:
                        continue
                    if midnight - 1 <= t < midnight and crescent_criterion(
                        t, lat, lon, conjunction
                    ):
                        return day + dt.timedelta(days=1)
                    if (
                        not america
                        and midnight <= t < midnight + 0.5
                        and in_mainland_america(lat, lon)
                        and crescent_criterion(t, lat, lon, conjunction)
                    ):
                        america = True
        # New Zealand dawn on the morning the month would begin ≈ 17:30 UTC on `day`.
        nz_dawn = to_jd(dt.datetime(day.year, day.month, day.day)) + 17.5 / 24
        if america and conjunction < nz_dawn:
            return day + dt.timedelta(days=1)
    return conj_day + dt.timedelta(days=2)


def conjunction_before(date: dt.date) -> float:
    """The last new moon strictly before `date` (00:00 UTC)."""
    target = to_jd(dt.datetime(date.year, date.month, date.day))
    k = math.floor((target - 2451550.09766) / 29.530588861) + 1
    while new_moon_jd(k) >= target:
        k -= 1
    return new_moon_jd(k)


def hijri_month_start(approx: dt.date) -> dt.date:
    """Start of the Hijri month that begins near `approx` (within about ±10 days)."""
    best = None
    for offset in (-15, 0, 15):
        conj = conjunction_before(approx + dt.timedelta(days=offset))
        start = month_start_after(conj)
        if best is None or abs((start - approx).days) < abs((best - approx).days):
            best = start
    assert best is not None
    return best


# ---- tabular Hijri calendar, only used to know roughly where to look ----


def _tabular_to_jd(year: int, month: int, day: int) -> float:
    return (
        day
        + math.ceil(29.5 * (month - 1))
        + (year - 1) * 354
        + (3 + 11 * year) // 30
        + 1948439.5
        - 1
    )


def approx_hijri_date(hijri_year: int, month: int, day: int = 1) -> dt.date:
    return from_jd(_tabular_to_jd(hijri_year, month, day)).date()


def hijri_years_in(year: int) -> list[int]:
    """Hijri years that overlap the Gregorian `year`."""
    first = int((year - 622) * 33 / 32)
    return [
        y
        for y in range(first - 1, first + 3)
        if approx_hijri_date(y, 1).year <= year <= approx_hijri_date(y + 1, 1).year
    ]
