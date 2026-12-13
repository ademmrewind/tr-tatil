# tr-tatil

**Turkish public holidays and working-day arithmetic for Python.** It includes Ramazan and Kurban Bayramı, which move every year with the Hijri calendar. They are taken from Diyanet's official dates where those are published, and **computed astronomically with Diyanet's own criterion** for every other year.

[![CI](https://github.com/ademmrewind/tr-tatil/actions/workflows/ci.yml/badge.svg)](https://github.com/ademmrewind/tr-tatil/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

```python
>>> from datetime import date
>>> import trtatil

>>> trtatil.is_holiday(date(2026, 5, 27))
True
>>> trtatil.holiday_on(date(2026, 5, 27)).name
'Kurban Bayramı 1. Gün'

>>> trtatil.working_days(date(2026, 5, 1), date(2026, 5, 31))   # arife counts as half a day
15.5
>>> trtatil.add_working_days(date(2026, 3, 18), 3)              # skips Ramazan Bayramı and the weekend
datetime.date(2026, 3, 24)
```

```console
$ trtatil 2026
01.01.2026  Perşembe   Yılbaşı
19.03.2026  Perşembe   Ramazan Bayramı Arifesi (yarım gün)
20.03.2026  Cuma       Ramazan Bayramı 1. Gün
21.03.2026  Cumartesi  Ramazan Bayramı 2. Gün
22.03.2026  Pazar      Ramazan Bayramı 3. Gün
23.04.2026  Perşembe   Ulusal Egemenlik ve Çocuk Bayramı
01.05.2026  Cuma       Emek ve Dayanışma Günü
19.05.2026  Salı       Atatürk'ü Anma, Gençlik ve Spor Bayramı
26.05.2026  Salı       Kurban Bayramı Arifesi (yarım gün)
27.05.2026  Çarşamba   Kurban Bayramı 1. Gün
…
```

## Install

```bash
pip install git+https://github.com/ademmrewind/tr-tatil.git
```

The package name is `trtatil`. It needs Python 3.9+ and has no dependencies.

## What is covered

All holidays in Law No. 2429 (*Ulusal Bayram ve Genel Tatiller Hakkında Kanun*):

| Holiday | Date | Notes |
| --- | --- | --- |
| Yılbaşı | 1 January | |
| Ulusal Egemenlik ve Çocuk Bayramı | 23 April | |
| Emek ve Dayanışma Günü | 1 May | since 2009 |
| Atatürk'ü Anma, Gençlik ve Spor Bayramı | 19 May | |
| Demokrasi ve Millî Birlik Günü | 15 July | since 2017 |
| Zafer Bayramı | 30 August | |
| Cumhuriyet Bayramı | 29 October | **28 October is a half day** (from 13:00) |
| Ramazan Bayramı | 1–3 Şevval | 3 days + **half-day arife** |
| Kurban Bayramı | 10–13 Zilhicce | 4 days + **half-day arife** |

When two holidays fall on the same day (19 May 2027 is also the 4th day of Kurban Bayramı), they are merged into one entry with both names. A full day always wins over a half day.

Years from **2017 to 2100** are supported. Before 2016 Diyanet used a different method, so earlier years are not computed.

## How the Bayram dates are found

Diyanet does not use a fixed arithmetic calendar. Since 2016 it follows the **International Hijri Calendar Union Congress (Istanbul, 2016)** criterion:

1. A new month begins on the day after the first evening on which, **anywhere on Earth before 24:00 UTC**, the Moon at sunset is at least **5° above the horizon** and at least **8° away from the Sun**.
2. If that happens only later, but **on mainland America**, the month still begins the next day, provided the new moon occurred before dawn in New Zealand.

`trtatil.astro` implements exactly this:

- **New moon times** come from the series in Meeus, *Astronomical Algorithms*, ch. 49. Accuracy is within a few minutes; the tests check it against the 8 April 2024 eclipse.
- **Sun and Moon positions** use the main terms of Meeus ch. 25 and 47, with a lunar-parallax correction for topocentric altitude.
- **Sunset** is computed on a world grid (every 4° of latitude and 3° of longitude), plus boxes for mainland America (islands such as Hawaii do not count).

**Validation:** the computation reproduces **all 21 month starts** that Diyanet published for 2020–2026 (Ramazan, Şevval and Zilhicce of every year). A simple arithmetic (tabular) Hijri calendar gets 9 of those 21 wrong by a day.

Published years come from the `OFFICIAL` table; other years are computed and flagged as estimates:

```python
>>> trtatil.bayram_dates(2026)          # (Ramazan Bayramı, Kurban Bayramı, estimated?)
(datetime.date(2026, 3, 20), datetime.date(2026, 5, 27), False)
>>> trtatil.bayram_dates(2030)
(..., ..., True)
```

Computed dates sit on the same rule Diyanet uses, but a month right on the visibility boundary can still come out one day off. For anything binding, such as payroll or legal deadlines, check the year against Diyanet's announcement and add it to `OFFICIAL`; a pull request is welcome too.

## API

| Function | |
| --- | --- |
| `holidays(year, include_half_days=True)` | list of `Holiday(date, name, name_en, kind, half_day, estimated)` |
| `holiday_on(date)` | the holiday on that date, or `None` |
| `is_holiday(date, count_half_days=False)` | full holiday? (optionally also arife / 28 Ekim) |
| `is_working_day(date, weekend={5, 6})` | not a weekend or a full holiday (half days count as working days) |
| `working_value(date)` | `1`, `0.5` (half day) or `0` |
| `working_days(start, end, half_days="half")` | inclusive count; half days as `0.5`, `"full"` or `"off"`; pass `weekend={6}` for six-day weeks |
| `add_working_days(date, n)` | deadline arithmetic, forwards or backwards |
| `next_holiday(after=None)` | the next holiday |
| `long_weekends(year)` | runs of 3+ consecutive days off |
| `bayram_dates(year)` | first days of both festivals and whether they are estimated |
| `to_ics(holidays, english=False)` | iCalendar text for calendar apps |

## Command line

```console
$ trtatil 2027                          # list (estimated dates are marked ~)
$ trtatil --en 2026                     # English names
$ trtatil 2026 --ics > tatiller.ics     # import into Google Calendar / Outlook
$ trtatil gun 27.05.2026                # 27.05.2026 Çarşamba: Kurban Bayramı 1. Gün
$ trtatil isgunu 01.05.2026 31.05.2026  # 15.5
$ trtatil ekle 2026-03-18 3             # 2026-03-24
$ trtatil kopru 2026                    # long weekends
$ trtatil siradaki                      # next holiday and how many days are left
```

## Development

```bash
git clone https://github.com/ademmrewind/tr-tatil.git && cd tr-tatil
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q        # includes the 21-date Diyanet validation and doctests
ruff check . && ruff format --check .
```

## License

[MIT](LICENSE) © Adem
