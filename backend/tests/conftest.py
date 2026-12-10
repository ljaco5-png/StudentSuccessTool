import os
import tempfile

# Point the app at a throwaway database before it is imported
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "import.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402

CANVAS_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-assignment-123
DTSTART:20261210T055900Z
SUMMARY:MP 6: Malloc [CS 341 AL1 Fall 2026]
URL:https://canvas.illinois.edu/courses/1/assignments/123
END:VEVENT
BEGIN:VEVENT
UID:event-calendar-event-9
DTSTART;VALUE=DATE:20261215
SUMMARY:Midterm 2 [CS 374]
END:VEVENT
BEGIN:VEVENT
UID:event-calendar-event-10
DTSTART:20261211T200000Z
SUMMARY:Course meeting with no brackets
END:VEVENT
END:VCALENDAR
"""

OUTLOOK_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:abc-123
DTSTART:20261210T220000Z
DTEND:20261210T230000Z
SUMMARY:CS 341 office hours
LOCATION:Siebel 0216
END:VEVENT
BEGIN:VEVENT
UID:abc-124
DTSTART;VALUE=DATE:20261212
SUMMARY:
END:VEVENT
END:VCALENDAR
"""


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A test client backed by a fresh, empty database for each test."""
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init()
    return TestClient(app)
