"""Command line.

trtatil 2026                       holidays of 2026
trtatil 2026 --ics > tatil.ics     calendar file
trtatil gun 2026-05-27             what is on this day?
trtatil isgunu 2026-05-01 2026-05-31
trtatil ekle 2026-03-18 5          5 working days later
trtatil kopru 2026                 long weekends
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import sys

from . import __version__
from .holidays import (
    add_working_days,
    holiday_on,
    holidays,
    long_weekends,
    next_holiday,
    working_days,
    working_value,
)
from .ics import to_ics

DAYS_TR = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _date(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        for fmt in ("%d.%m.%Y", "%d/%m/%Y"):
            with contextlib.suppress(ValueError):
                return dt.datetime.strptime(text, fmt).date()
    raise argparse.ArgumentTypeError(f"invalid date {text!r} (use 2026-05-27 or 27.05.2026)")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            with contextlib.suppress(ValueError, OSError):
                stream.reconfigure(encoding="utf-8", errors="replace")

    argv = list(sys.argv[1:] if argv is None else argv)
    # "trtatil 2026" (and "trtatil --en 2026") shortcut for the year listing.
    first = next((i for i, a in enumerate(argv) if not a.startswith("-")), None)
    if first is not None and argv[first].isdigit():
        argv.insert(first, "yil")

    p = argparse.ArgumentParser(
        prog="trtatil",
        description="Türkiye resmi tatilleri ve iş günü hesabı / Turkish public holidays.",
    )
    p.add_argument("--version", action="version", version=f"trtatil {__version__}")
    p.add_argument("--en", action="store_true", help="English names")
    sub = p.add_subparsers(dest="command", metavar="COMMAND")

    y = sub.add_parser("yil", aliases=["year"], help="list the holidays of a year")
    y.add_argument("year", type=int)
    y.add_argument("--ics", action="store_true", help="print an iCalendar file")
    y.add_argument(
        "--full-days-only", action="store_true", help="leave out half days (arife, 28 Ekim)"
    )

    g = sub.add_parser("gun", aliases=["day"], help="what kind of day is DATE?")
    g.add_argument("date", type=_date, nargs="?", default=dt.date.today())

    w = sub.add_parser(
        "isgunu", aliases=["workdays"], help="working days between two dates (inclusive)"
    )
    w.add_argument("start", type=_date)
    w.add_argument("end", type=_date)
    w.add_argument("--saturday", action="store_true", help="Saturday is a working day")
    w.add_argument("--half-days", choices=("half", "full", "off"), default="half")

    a = sub.add_parser("ekle", aliases=["add"], help="the date N working days after DATE")
    a.add_argument("date", type=_date)
    a.add_argument("n", type=int)
    a.add_argument("--saturday", action="store_true")

    k = sub.add_parser("kopru", aliases=["long-weekends"], help="runs of 3+ days off in a year")
    k.add_argument("year", type=int)

    sub.add_parser("siradaki", aliases=["next"], help="the next holiday")

    args = p.parse_args(argv)
    names = DAYS_EN if args.en else DAYS_TR
    try:
        if args.command in ("yil", "year"):
            hs = holidays(args.year, include_half_days=not args.full_days_only)
            if args.ics:
                sys.stdout.write(to_ics(hs, english=args.en))
                return 0
            for h in hs:
                name = h.name_en if args.en else h.name
                half = (" (half day)" if args.en else " (yarım gün)") if h.half_day else ""
                est = "  ~" if h.estimated else ""
                print(f"{h.date:%d.%m.%Y}  {names[h.date.weekday()]:<10} {name}{half}{est}")
            if any(h.estimated for h in hs):
                print(
                    "\n~ "
                    + (
                        "estimated: computed astronomically, not yet officially announced"
                        if args.en
                        else "tahmini: astronomik hesap, henüz resmi takvimde yok"
                    )
                )
        elif args.command in ("gun", "day"):
            h = holiday_on(args.date)
            value = working_value(args.date)
            label = names[args.date.weekday()]
            if h:
                print(
                    f"{args.date:%d.%m.%Y} {label}: {h.name_en if args.en else h.name}{' (yarım gün)' if h.half_day and not args.en else ' (half day)' if h.half_day else ''}"
                )
            elif value == 0:
                print(f"{args.date:%d.%m.%Y} {label}: {'weekend' if args.en else 'hafta sonu'}")
            else:
                print(f"{args.date:%d.%m.%Y} {label}: {'working day' if args.en else 'iş günü'}")
        elif args.command in ("isgunu", "workdays"):
            weekend = {6} if args.saturday else {5, 6}
            n = working_days(args.start, args.end, weekend=weekend, half_days=args.half_days)
            print(f"{n:g}")
        elif args.command in ("ekle", "add"):
            weekend = {6} if args.saturday else {5, 6}
            print(add_working_days(args.date, args.n, weekend=weekend).isoformat())
        elif args.command in ("kopru", "long-weekends"):
            for start, end in long_weekends(args.year):
                days = (end - start).days + 1
                print(f"{start:%d.%m.%Y} – {end:%d.%m.%Y}  {days} {'days' if args.en else 'gün'}")
        else:
            h = next_holiday()
            delta = (h.date - dt.date.today()).days
            print(
                f"{h.date:%d.%m.%Y} {h.name_en if args.en else h.name} ({delta} {'days' if args.en else 'gün'})"
            )
    except ValueError as error:
        print(f"trtatil: {error}", file=sys.stderr)
        return 2
    return 0
