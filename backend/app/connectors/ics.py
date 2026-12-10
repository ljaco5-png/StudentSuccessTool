"""Shared .ics handling for Canvas and Outlook (both export iCalendar feeds)."""
from datetime import date, datetime, time, timezone

import httpx
from icalendar import Calendar


def fetch(url: str) -> bytes:
    # Outlook publishes feeds as webcal:// links; they're plain https underneath.
    url = url.replace("webcal://", "https://", 1)
    r = httpx.get(url, follow_redirects=True, timeout=20)
    r.raise_for_status()
    return r.content


def _to_dt(value) -> tuple[datetime, bool]:
    """Return (aware datetime, is_all_day)."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value, False
    if isinstance(value, date):
        return datetime.combine(value, time.min, tzinfo=timezone.utc), True
    raise ValueError(f"Unsupported date value: {value!r}")


def parse(raw: bytes) -> list[dict]:
    """Parse VEVENTs into plain dicts; the platform connector maps them to Event."""
    cal = Calendar.from_ical(raw)
    out = []
    for ev in cal.walk("VEVENT"):
        if "DTSTART" not in ev:
            continue
        start, all_day = _to_dt(ev.decoded("DTSTART"))
        end = _to_dt(ev.decoded("DTEND"))[0] if "DTEND" in ev else None
        out.append(
            {
                "uid": str(ev.get("UID", "")),
                "summary": str(ev.get("SUMMARY", "")).strip(),
                "description": str(ev.get("DESCRIPTION", "")),
                "location": str(ev.get("LOCATION", "")),
                "url": str(ev.get("URL", "")),
                "start": start,
                "end": end,
                "all_day": all_day,
            }
        )
    return out
