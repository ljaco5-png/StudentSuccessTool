"""Unit tests: each connector turns platform data into the unified Event format."""
from datetime import datetime, timezone
from types import SimpleNamespace

from app.connectors import canvas, gradescope, outlook
from app.sample import _ics, sample_events

from .conftest import CANVAS_ICS, OUTLOOK_ICS


# ---------- Canvas ----------

def test_canvas_extracts_course_code_from_title():
    events = {e.title: e for e in canvas.to_events(CANVAS_ICS)}
    assert "MP 6: Malloc" in events
    assert events["MP 6: Malloc"].course == "CS 341"


def test_canvas_detects_assignments_and_exams():
    events = {e.title: e for e in canvas.to_events(CANVAS_ICS)}
    assert events["MP 6: Malloc"].kind == "due"
    assert events["Midterm 2"].kind == "exam"
    assert events["Course meeting with no brackets"].kind == "event"


def test_canvas_handles_missing_course_and_all_day():
    events = {e.title: e for e in canvas.to_events(CANVAS_ICS)}
    assert events["Course meeting with no brackets"].course == ""
    assert events["Midterm 2"].all_day is True
    assert events["MP 6: Malloc"].all_day is False


def test_canvas_keeps_time_and_link():
    e = next(e for e in canvas.to_events(CANVAS_ICS) if e.title == "MP 6: Malloc")
    assert e.start == datetime(2026, 12, 10, 5, 59, tzinfo=timezone.utc)
    assert e.url.endswith("/assignments/123")
    assert e.source == "canvas"


# ---------- Outlook ----------

def test_outlook_parses_events_with_location_and_end():
    events = outlook.to_events(OUTLOOK_ICS)
    oh = next(e for e in events if e.title == "CS 341 office hours")
    assert oh.location == "Siebel 0216"
    assert oh.kind == "event"
    assert (oh.end - oh.start).total_seconds() == 3600


def test_outlook_gives_untitled_events_a_placeholder():
    titles = [e.title for e in outlook.to_events(OUTLOOK_ICS)]
    assert "(no title)" in titles


def test_outlook_ids_are_unique():
    events = outlook.to_events(OUTLOOK_ICS)
    assert len({e.id for e in events}) == len(events)


# ---------- Gradescope (library mocked, no real login) ----------

class FakeAccount:
    def get_courses(self):
        return {"student": {"111": SimpleNamespace(name="CS 374")}, "instructor": {}}

    def get_assignments(self, course_id):
        return [
            SimpleNamespace(assignment_id="9", name="Homework 11",
                            due_date=datetime(2026, 12, 11, 4, 0, tzinfo=timezone.utc),
                            submissions_status="No Submission"),
            SimpleNamespace(assignment_id="10", name="Homework 10",
                            due_date=datetime(2026, 12, 4, 4, 0),  # naive datetime
                            submissions_status="Submitted"),
            SimpleNamespace(assignment_id="11", name="Ungraded survey",
                            due_date=None, submissions_status=""),
        ]


class FakeConnection:
    def __init__(self):
        self.account = None

    def login(self, email, password):
        if password != "right":
            raise ValueError("Invalid credentials.")
        self.account = FakeAccount()

    def logout(self):
        pass


def test_gradescope_maps_assignments(monkeypatch):
    monkeypatch.setattr(gradescope, "GSConnection", FakeConnection)
    events = {e.title: e for e in gradescope.fetch("me@illinois.edu", "right")}
    assert set(events) == {"Homework 11", "Homework 10"}  # no-due-date item skipped
    hw = events["Homework 11"]
    assert hw.course == "CS 374" and hw.kind == "due" and hw.source == "gradescope"
    assert hw.url == "https://www.gradescope.com/courses/111/assignments/9"


def test_gradescope_marks_submitted_as_done(monkeypatch):
    monkeypatch.setattr(gradescope, "GSConnection", FakeConnection)
    events = {e.title: e for e in gradescope.fetch("me@illinois.edu", "right")}
    assert events["Homework 10"].done is True
    assert events["Homework 11"].done is False
    assert events["Homework 10"].start.tzinfo is not None


def test_gradescope_bad_login_raises(monkeypatch):
    monkeypatch.setattr(gradescope, "GSConnection", FakeConnection)
    try:
        gradescope.fetch("me@illinois.edu", "wrong")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


# ---------- Sample data ----------

def test_sample_ics_round_trips_through_real_parsers():
    assert len(canvas.to_events(_ics("canvas").encode())) == len(sample_events("canvas"))
    assert len(outlook.to_events(_ics("outlook").encode())) == len(sample_events("outlook"))
    c = canvas.to_events(_ics("canvas").encode())
    assert {e.course for e in c} >= {"CS 341", "CS 374"}
