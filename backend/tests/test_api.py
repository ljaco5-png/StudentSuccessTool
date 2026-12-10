"""API tests: the endpoints the frontend calls, end to end against a temp database."""
from app.connectors import gradescope

from .conftest import CANVAS_ICS, OUTLOOK_ICS
from .test_connectors import FakeConnection


def upload(client, source, data):
    return client.post(f"/api/import/{source}/file", files={"file": ("cal.ics", data, "text/calendar")})


def test_starts_empty(client):
    assert client.get("/api/events").json() == []


def test_import_canvas_file(client):
    r = upload(client, "canvas", CANVAS_ICS)
    assert r.status_code == 200 and r.json() == {"imported": 3}
    assert {e["source"] for e in client.get("/api/events").json()} == {"canvas"}


def test_import_outlook_file(client):
    assert upload(client, "outlook", OUTLOOK_ICS).json() == {"imported": 2}


def test_events_from_all_sources_are_merged_and_sorted(client):
    upload(client, "canvas", CANVAS_ICS)
    upload(client, "outlook", OUTLOOK_ICS)
    events = client.get("/api/events").json()
    assert {e["source"] for e in events} == {"canvas", "outlook"}
    starts = [e["start"] for e in events]
    assert starts == sorted(starts)


def test_bad_file_is_rejected(client):
    r = upload(client, "canvas", b"this is not a calendar")
    assert r.status_code == 400


def test_unknown_source_is_rejected(client):
    assert upload(client, "piazza", CANVAS_ICS).status_code == 404
    assert client.post("/api/sample/piazza").status_code == 404


def test_mark_done_and_it_survives_reimport(client):
    upload(client, "canvas", CANVAS_ICS)
    first = client.get("/api/events").json()[0]
    assert client.patch(f"/api/events/{first['id']}", json={"done": True}).status_code == 200
    upload(client, "canvas", CANVAS_ICS)  # re-sync
    again = next(e for e in client.get("/api/events").json() if e["id"] == first["id"])
    assert again["done"] is True


def test_mark_done_unknown_id_404(client):
    assert client.patch("/api/events/nope", json={"done": True}).status_code == 404


def test_reimport_replaces_instead_of_duplicating(client):
    upload(client, "canvas", CANVAS_ICS)
    upload(client, "canvas", CANVAS_ICS)
    assert len(client.get("/api/events").json()) == 3


def test_disconnect_removes_only_that_source(client):
    upload(client, "canvas", CANVAS_ICS)
    upload(client, "outlook", OUTLOOK_ICS)
    client.delete("/api/source/canvas")
    assert {e["source"] for e in client.get("/api/events").json()} == {"outlook"}


def test_sample_data_for_all_sources(client):
    r = client.post("/api/sample/all")
    assert r.status_code == 200 and r.json()["imported"] == 19
    assert {e["source"] for e in client.get("/api/events").json()} == {"canvas", "gradescope", "outlook"}


def test_sample_data_for_one_source(client):
    assert client.post("/api/sample/gradescope").json() == {"imported": 5}


def test_gradescope_import_with_mocked_login(client, monkeypatch):
    monkeypatch.setattr(gradescope, "GSConnection", FakeConnection)
    r = client.post("/api/import/gradescope", json={"email": "me@illinois.edu", "password": "right"})
    assert r.json() == {"imported": 2}
    bad = client.post("/api/import/gradescope", json={"email": "me@illinois.edu", "password": "wrong"})
    assert bad.status_code == 401


def test_gradescope_without_credentials_is_400(client, monkeypatch):
    monkeypatch.delenv("GRADESCOPE_EMAIL", raising=False)
    monkeypatch.delenv("GRADESCOPE_PASSWORD", raising=False)
    assert client.post("/api/import/gradescope", json={}).status_code == 400


def test_feed_url_without_url_or_env_is_400(client, monkeypatch):
    monkeypatch.delenv("CANVAS_ICS_URL", raising=False)
    assert client.post("/api/import/canvas/url", json={}).status_code == 400
