"""Unified data model. Every connector maps its platform's data into Event."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Source = Literal["canvas", "gradescope", "outlook"]
Kind = Literal["due", "exam", "event"]


class Event(BaseModel):
    id: str                 # stable per source, e.g. "canvas-<uid>"
    source: Source
    title: str
    course: str = ""
    location: str = ""
    description: str = ""   # free text, used by search
    kind: Kind = "event"
    start: datetime         # due time for deadlines
    end: datetime | None = None
    all_day: bool = False
    url: str = ""
    done: bool = False


class FeedRequest(BaseModel):
    url: str | None = None  # falls back to the URL in .env


class GradescopeRequest(BaseModel):
    email: str | None = None     # falls back to .env
    password: str | None = None


class DonePatch(BaseModel):
    done: bool


class SearchHit(BaseModel):
    event: Event
    score: float
