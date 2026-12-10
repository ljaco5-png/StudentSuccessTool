"""FastAPI app. Run from backend/:  uvicorn app.main:app --reload"""
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, File, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from . import db  # noqa: E402
from .connectors import canvas, gradescope, outlook  # noqa: E402
from .models import DonePatch, Event, FeedRequest, GradescopeRequest, SearchHit  # noqa: E402
from .search import search  # noqa: E402
from .sample import sample_events  # noqa: E402

SOURCES = ("canvas", "gradescope", "outlook")

app = FastAPI(title="Student Aggregate Success Tool")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
db.init()

ICS = {"canvas": (canvas, "CANVAS_ICS_URL"), "outlook": (outlook, "OUTLOOK_ICS_URL")}


@app.get("/api/events", response_model=list[Event])
def list_events():
    return db.all_events()


@app.get("/api/search", response_model=list[SearchHit])
def search_events(q: str, k: int = 20):
    """Ranked search (Okapi BM25) over title, course, location and description."""
    return [SearchHit(event=h.event, score=h.score) for h in search(db.all_events(), q, k)]


@app.post("/api/import/{source}/url")
def import_feed_url(source: str, body: FeedRequest):
    if source not in ICS:
        raise HTTPException(404, "Only canvas and outlook import from a feed URL")
    module, env_key = ICS[source]
    url = body.url or os.getenv(env_key)
    if not url:
        raise HTTPException(400, f"No URL given and {env_key} is not set")
    try:
        events = module.from_url(url)
    except Exception as e:
        raise HTTPException(502, f"Could not read feed: {e}")
    return {"imported": db.replace_source(source, events)}


@app.post("/api/import/{source}/file")
async def import_feed_file(source: str, file: UploadFile = File(...)):
    if source not in ICS:
        raise HTTPException(404, "Only canvas and outlook import from a file")
    try:
        events = ICS[source][0].to_events(await file.read())
    except Exception as e:
        raise HTTPException(400, f"Not a valid .ics file: {e}")
    return {"imported": db.replace_source(source, events)}


@app.post("/api/import/gradescope")
def import_gradescope(body: GradescopeRequest):
    email = body.email or os.getenv("GRADESCOPE_EMAIL")
    password = body.password or os.getenv("GRADESCOPE_PASSWORD")
    if not (email and password):
        raise HTTPException(400, "Gradescope email/password missing (set them in .env)")
    try:
        events = gradescope.fetch(email, password)
    except ValueError:
        raise HTTPException(401, "Gradescope rejected the login")
    except Exception as e:
        raise HTTPException(502, f"Gradescope import failed: {e}")
    return {"imported": db.replace_source("gradescope", events)}


@app.post("/api/sample/{source}")
def load_sample(source: str):
    """Demo data for one platform (or 'all'), so the app can be tried without accounts."""
    sources = list(SOURCES) if source == "all" else [source]
    if any(s not in SOURCES for s in sources):
        raise HTTPException(404, "Unknown source")
    return {"imported": sum(db.replace_source(s, sample_events(s)) for s in sources)}


@app.patch("/api/events/{event_id}")
def mark_done(event_id: str, body: DonePatch):
    if not db.set_done(event_id, body.done):
        raise HTTPException(404, "Event not found")
    return {"ok": True}


@app.delete("/api/source/{source}")
def disconnect(source: str):
    if source not in SOURCES:
        raise HTTPException(404, "Unknown source")
    db.clear_source(source)
    return {"ok": True}
