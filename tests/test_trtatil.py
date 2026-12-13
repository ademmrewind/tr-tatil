import datetime as dt

import pytest

import trtatil as tt
from trtatil import astro
from trtatil.cli import main

D = dt.date

# Month starts announced by Diyanet (1 Ramazan, 1 Şevval = Ramazan Bayramı,
# 1 Zilhicce; Kurban Bayramı is 1 Zilhicce + 9 days).
DIYANET_MONTH_STARTS = [
    "2020-04-24", "2020-05-24", "2020-07-22", "2021-04-13", "2021-05-13", "2021-07-11",
    "2022-04-02", "2022-05-02", "2022-06-30", "2023-03-23", "2023-04-21", "2023-06-19",
    "2024-03-11", "2024-04-10", "2024-06-07", "2025-03-01", "2025-03-30", "2025-05-28",
    "2026-02-19", "2026-03-20", "2026-05-18",
]  # fmt: skip


@pytest.mark.parametrize("start", DIYANET_MONTH_STARTS)
def test_astronomical_rule_reproduces_diyanet(start):
    """The 2016 criterion, as implemented, matches every published date."""
    day = D.fromisoformat(start)
    assert astro.hijri_month_start(day) == day


def test_computed_festivals_match_official_table():
    # Compute each official year as if it were not in the table.
    for year, (ramazan, kurban) in list(tt.OFFICIAL.items()):
        saved = tt.OFFICIAL.pop(year)
        tt.bayram_dates.cache_clear()
        try:
            r, k, estimated = tt.bayram_dates(year)
        finally:
            tt.OFFICIAL[year] = saved
            tt.bayram_dates.cache_clear()
        assert (r, k, estimated) == (ramazan, kurban, True), year


def test_new_moon_accuracy():
    # 2024-04-08 total solar eclipse: conjunction at 18:20 UTC (USNO 18:21).
    jd = astro.conjunction_before(D(2024, 4, 9))
    t = astro.from_jd(jd)
    assert t.date() == D(2024, 4, 8) and abs((t.hour * 60 + t.minute) - (18 * 60 + 21)) <= 5


def test_holidays_2026():
    hs = tt.holidays(2026)
    names = {h.date: h.name for h in hs}
    assert names[D(2026, 3, 19)] == "Ramazan Bayramı Arifesi"
    assert names[D(2026, 3, 20)] == "Ramazan Bayramı 1. Gün"
    assert names[D(2026, 5, 30)] == "Kurban Bayramı 4. Gün"
    assert names[D(2026, 7, 15)] == "Demokrasi ve Millî Birlik Günü"
    assert [h.date for h in hs if h.half_day] == [D(2026, 3, 19), D(2026, 5, 26), D(2026, 10, 28)]
    assert len(hs) == 7 + 1 + 4 + 5  # fixed + 28 Ekim + Ramazan (arife+3) + Kurban (arife+4)
    assert not any(h.estimated for h in hs)


def test_coinciding_holidays_keep_the_full_day():
    # 1 May 2022 was also Ramazan Bayramı arifesi: it stays a full holiday.
    h = tt.holiday_on(D(2022, 5, 1))
    assert h is not None and not h.half_day


def test_coinciding_full_days_are_merged():
    h = tt.holiday_on(D(2027, 5, 19))
    assert h is not None and "Gençlik ve Spor" in h.name and "Kurban Bayramı 4. Gün" in h.name
    assert h.estimated  # 2027 is not in the official table yet


def test_fixed_holidays_by_year():
    assert tt.holiday_on(D(2017, 7, 15)) is not None
    with pytest.raises(ValueError):
        tt.holidays(2016)
    assert all(h.estimated for h in tt.holidays(2030) if h.kind == "religious")


def test_working_days():
    assert tt.working_days(D(2026, 5, 1), D(2026, 5, 31)) == 15.5
    assert tt.working_days(D(2026, 5, 1), D(2026, 5, 31), half_days="full") == 16
    assert tt.working_days(D(2026, 5, 1), D(2026, 5, 31), half_days="off") == 15
    assert tt.working_days(D(2026, 5, 31), D(2026, 5, 1)) == -15.5
    assert (
        tt.working_days(D(2026, 5, 1), D(2026, 5, 31), weekend={6}) == 19.5
    )  # 4 working Saturdays (30 May is Kurban Bayramı)
    with pytest.raises(ValueError):
        tt.working_days(D(2026, 1, 1), D(2026, 1, 2), half_days="maybe")


def test_add_working_days_and_next_holiday():
    # Wed 18 Mar 2026 + 3: Thu 19 (arife, half day counts), Mon 23, Tue 24.
    assert tt.add_working_days(D(2026, 3, 18), 3) == D(2026, 3, 24)
    assert tt.add_working_days(D(2026, 3, 24), -3) == D(2026, 3, 18)
    assert tt.next_holiday(D(2026, 12, 13)).date == D(2027, 1, 1)
    assert tt.next_holiday(D(2026, 10, 27), include_half_days=True).date == D(2026, 10, 28)


def test_long_weekends_2026():
    runs = tt.long_weekends(2026)
    assert (D(2026, 5, 27), D(2026, 5, 31)) in runs  # Kurban Bayramı Wed–Sat + Sunday
    assert (D(2026, 3, 20), D(2026, 3, 22)) in runs  # Ramazan Bayramı Fri–Sun


def test_ics():
    text = tt.to_ics(tt.holidays(2026))
    assert text.startswith("BEGIN:VCALENDAR\r\n") and text.count("BEGIN:VEVENT") == 17
    assert "DTSTART;VALUE=DATE:20260520" not in text and "DTSTART;VALUE=DATE:20260527" in text
    assert "SUMMARY:Kurban Bayramı Arifesi (yarım gün)" in text


def test_cli(capsys):
    assert main(["2026"]) == 0
    out = capsys.readouterr().out
    assert "20.03.2026  Cuma       Ramazan Bayramı 1. Gün" in out and "~" not in out
    assert main(["2030"]) == 0
    assert "tahmini" in capsys.readouterr().out
    assert main(["gun", "2026-05-27"]) == 0
    assert "Kurban Bayramı 1. Gün" in capsys.readouterr().out
    assert main(["isgunu", "01.05.2026", "31.05.2026"]) == 0
    assert capsys.readouterr().out.strip() == "15.5"
    assert main(["ekle", "2026-03-18", "3"]) == 0
    assert capsys.readouterr().out.strip() == "2026-03-24"
    assert main(["--en", "2026", "--ics"]) == 0
    assert "SUMMARY:Eid al-Adha" in capsys.readouterr().out
    assert main(["2015"]) == 2
