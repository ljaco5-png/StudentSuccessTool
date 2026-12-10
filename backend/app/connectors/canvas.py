"""Canvas connector.

Canvas → Calendar → "Calendar Feed" gives a private .ics URL that includes
assignment due dates and course events. Titles look like:
    "MP 6: Malloc [CS 341 AL1 Fall 2026]"
"""
import re

from ..models import Event
from . import ics

COURSE_RE = re.compile(r"\s*\[([^\]]+)\]\s*$")
EXAM_RE = re.compile(r"\b(exam|midterm|final|quiz)\b", re.I)
COURSE_CODE_RE = re.compile(r"^([A-Z]{2,4}\s?\d{3})")


def _split_course(summary: str) -> tuple[str, str]:
    m = COURSE_RE.search(summary)
    if not m:
        return summary, ""
    bracket = m.group(1)
    code = COURSE_CODE_RE.match(bracket)
    return summary[: m.start()].strip(), (code.group(1) if code else bracket)


def to_events(raw: bytes) -> list[Event]:
    events = []
    for item in ics.parse(raw):
        title, course = _split_course(item["summary"])
        is_assignment = "assignment" in item["uid"] or "assignment" in item["url"]
        kind = "exam" if EXAM_RE.search(title) else ("due" if is_assignment else "event")
        events.append(
            Event(
                id=f"canvas-{item['uid'] or title}",
                source="canvas",
                title=title,
                course=course,
                location=item["location"],
                description=item["description"][:2000],
                kind=kind,
                start=item["start"],
                end=item["end"],
                all_day=item["all_day"],
                url=item["url"],
            )
        )
    return events


def from_url(url: str) -> list[Event]:
    return to_events(ics.fetch(url))
