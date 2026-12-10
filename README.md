# Student Aggregate Success Tool

One dashboard for student deadlines and events from **Canvas**, **Gradescope** and **Outlook**.

```
frontend/   React + TypeScript (Vite) — connect tiles, 14-day strip, agenda list
backend/    Python + FastAPI + SQLite — one connector per platform
  app/sample.py                 Demo data (dates relative to today)
  sample_data/                  Sample .ics files for testing uploads
  tests/                        pytest suite
  app/connectors/canvas.py      Canvas Calendar Feed (.ics)
  app/connectors/outlook.py     Outlook published calendar (.ics)
  app/connectors/gradescope.py  Gradescope via the unofficial gradescopeapi library
  app/models.py                 Unified Event schema every connector maps into
```

## Quick demo (no accounts needed)

1. Start the backend and frontend (see **Run it locally** below).
2. Open http://localhost:5173 and click **Load sample data for all 3 platforms**.
   Each platform's import window also has a **Use sample data** button.
3. To try the real `.ics` import path, upload `backend/sample_data/canvas_sample.ics`
   or `outlook_sample.ics` in the Canvas or Outlook window.
   Sample dates are relative to today; to refresh the files, run `python -m app.sample` from `backend/`.

Things to try: mark items done, toggle platforms on/off, search, click a day in the 14-day strip,
re-sync a platform (done checkmarks are kept), and disconnect a platform.

## Run it locally

**Backend** (Python 3.10+):
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then fill in your values
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

**Frontend** (Node 18+), in a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The dev server forwards `/api` to the backend.

## Running the tests

```bash
cd backend
pytest -v
```
26 tests cover:
- **Connectors** (`tests/test_connectors.py`): Canvas course-code and exam detection, all-day events,
  Outlook locations/durations, Gradescope mapping with the login mocked (no real account needed)
- **API** (`tests/test_api.py`): importing, merging and sorting sources, invalid files, mark-done that survives
  re-sync, disconnecting, sample data, and error codes for missing credentials

GitHub Actions (`.github/workflows/tests.yml`) runs the backend tests and a type-checked frontend build on every push.

## Connecting each platform

| Platform | How | Where to get it |
|---|---|---|
| Canvas | Feed URL or `.ics` upload | Canvas → Calendar → **Calendar Feed** |
| Outlook | Feed URL or `.ics` upload | Outlook web → Settings → Calendar → Shared calendars → **Publish a calendar** (ICS link) |
| Gradescope | Email + password | Set in `backend/.env`. If you sign in with school SSO, set a Gradescope password first via **Forgot password**. |

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/events` | All imported items, sorted by date |
| POST | `/api/import/{canvas\|outlook}/url` | Import from a feed URL (`{"url": ...}`, or blank to use `.env`) |
| POST | `/api/import/{canvas\|outlook}/file` | Import an uploaded `.ics` file |
| POST | `/api/import/gradescope` | Sign in and import assignments |
| PATCH | `/api/events/{id}` | Mark done/undone (`{"done": true}`) |
| POST | `/api/sample/{source\|all}` | Load demo data |
| DELETE | `/api/source/{source}` | Remove a platform's items |

## Security notes
- Never commit `backend/.env` (it's in `.gitignore`). Canvas/Outlook feed URLs are private, so treat them like passwords too.
- This is a single-user local tool. Before hosting it for others, add user accounts and encrypt stored credentials.

## Next steps
- Scheduled background sync (e.g. APScheduler) instead of manual re-sync
- More connectors (PrairieLearn, Campuswire, Ed) following the same `to_events` pattern
- Evaluation: timed "find your next 3 deadlines" task vs. individual platforms, plus a Google Forms SUS survey
