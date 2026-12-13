"""iCalendar export, so the holidays can be imported into any calendar app."""

from __future__ import annotations

import datetime as dt

from .holidays import Holiday


def _escape(text: str) -> str:
    """RFC 5545 text escaping."""
    for raw, escaped in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\n", "\\n")):
        text = text.replace(raw, escaped)
    return text


def to_ics(holidays: list[Holiday], *, english: bool = False) -> str:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//trtatil//Turkish public holidays//EN",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{'Public holidays in Turkey' if english else 'Türkiye resmi tatilleri'}",
    ]
    for h in holidays:
        name = h.name_en if english else h.name
        if h.half_day:
            name += " (half day)" if english else " (yarım gün)"
        if h.estimated:
            name += " (estimated)" if english else " (tahmini)"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{h.date:%Y%m%d}-{h.kind}@trtatil",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{h.date:%Y%m%d}",
            f"DTEND;VALUE=DATE:{h.date + dt.timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{_escape(name)}",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
