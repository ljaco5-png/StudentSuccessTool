"""Sample data so anyone can try the app without real accounts.

Dates are generated relative to today, so the demo never looks stale.

  - The API uses sample_events() for the "Use sample data" buttons.
  - `python -m app.sample` writes sample .ics files to backend/sample_data/
    for testing the real .ics upload path.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import Event, Source

# (title, course or location, kind, days from today, hour, minute[, minutes long])
DATA = {
    "canvas": [
        ("MP 6: Malloc", "CS 341", "due", -1, 23, 59),
        ("Quiz 9", "CS 374", "due", 0, 23, 59),
        ("Homework 10", "CS 361", "due", 2, 22, 0),
        ("Lab 12: Networking", "CS 341", "due", 4, 23, 59),
        ("Midterm 2", "CS 374", "exam", 6, 19, 0),
        ("Project milestone 3", "CS 411", "due", 9, 23, 59),
        ("Final exam", "CS 341", "exam", 13, 8, 0),
    ],
    "gradescope": [
        ("Homework 11", "CS 374", "due", 1, 22, 0),
        ("Written problem set 9", "CS 361", "due", 3, 23, 59),
        ("MP 6 code review", "CS 341", "due", 5, 17, 0),
        ("Homework 12", "CS 374", "due", 8, 22, 0),
        ("Project report", "CS 411", "due", 12, 23, 59),
    ],
    "outlook": [
        ("CS 341 office hours", "Siebel 0216", "event", 0, 16, 0, 60),
        ("Study group: CS 374", "Grainger Library", "event", 1, 19, 0, 90),
        ("Career fair prep", "ECEB 1002", "event", 2, 12, 0, 60),
        ("Advising appointment", "Siebel Center", "event", 5, 10, 30, 30),
        ("CS 374 review session", "Lincoln Hall 1092", "event", 5, 18, 0, 120),
        ("ACM general meeting", "Siebel 2405", "event", 7, 18, 30, 60),
        ("CS 411 team sync", "Zoom", "event", 10, 15, 0, 45),
    ],
}


def _at(days: int, hour: int, minute: int) -> datetime:
    today = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return today + timedelta(days=days, hours=hour, minutes=minute)


def sample_events(source: Source) -> list[Event]:
    events = []
    for i, row in enumerate(DATA[source]):
        title, where, kind, days, h, m = row[:6]
        start = _at(days, h, m)
        is_event = source == "outlook"
        events.append(
            Event(
                id=f"{source}-sample-{i}",
                source=source,
                title=title,
                course="" if is_event else where,
                location=where if is_event else "",
                kind=kind,
                start=start,
                end=start + timedelta(minutes=row[6]) if is_event else None,
            )
        )
    return events


def _utc(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _ics(source: Source) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//SAST sample {source}//EN"]
    for i, e in enumerate(sample_events(source)):
        if source == "canvas":
            # Mimic Canvas: assignment UIDs and "[COURSE ...]" title suffix
            uid = f"event-assignment-sample-{i}" if e.kind == "due" else f"event-calendar-event-sample-{i}"
            summary = f"{e.title} [{e.course} Sample]"
        else:
            uid = f"outlook-sample-{i}"
            summary = e.title
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTART:{_utc(e.start)}"]
        if e.end:
            lines.append(f"DTEND:{_utc(e.end)}")
        lines.append(f"SUMMARY:{summary}")
        if e.location:
            lines.append(f"LOCATION:{e.location}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "sample_data"
    out.mkdir(exist_ok=True)
    for src in ("canvas", "outlook"):
        path = out / f"{src}_sample.ics"
        path.write_text(_ics(src), newline="")
        print(f"Wrote {path}")
