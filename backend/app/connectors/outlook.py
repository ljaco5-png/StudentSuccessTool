"""Outlook connector.

Outlook on the web → Settings → Calendar → Shared calendars → Publish a calendar
gives an ICS link. (Microsoft Graph is the long-term option, but UIUC's tenant
may block third-party app consent, so the ICS link is the safe starting point.)
"""
from ..models import Event
from . import ics


def to_events(raw: bytes) -> list[Event]:
    return [
        Event(
            id=f"outlook-{item['uid'] or item['summary']}-{item['start'].isoformat()}",
            source="outlook",
            title=item["summary"] or "(no title)",
            location=item["location"],
                description=item["description"][:2000],
            kind="event",
            start=item["start"],
            end=item["end"],
            all_day=item["all_day"],
            url=item["url"],
        )
        for item in ics.parse(raw)
    ]


def from_url(url: str) -> list[Event]:
    return to_events(ics.fetch(url))
