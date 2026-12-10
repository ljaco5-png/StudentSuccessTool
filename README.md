# Student Aggregate Success Tool

One dashboard for student deadlines and events from **Canvas**, **Gradescope** and **Outlook**.

```
frontend/   React + TypeScript (Vite) — connect tiles, 14-day strip, agenda list
backend/    Python + FastAPI + SQLite — one connector per platform
  app/connectors/canvas.py      Canvas Calendar Feed (.ics)
  app/connectors/outlook.py     Outlook published calendar (.ics)
  app/connectors/gradescope.py  Gradescope via the unofficial gradescopeapi library
  app/models.py                 Unified Event schema every connector maps into
```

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
| DELETE | `/api/source/{source}` | Remove a platform's items |

## Security notes
- Never commit `backend/.env` (it's in `.gitignore`). Canvas/Outlook feed URLs are private, so treat them like passwords too.
- This is a single-user local tool. Before hosting it for others, add user accounts and encrypt stored credentials.

## Next steps
- Scheduled background sync (e.g. APScheduler) instead of manual re-sync
- More connectors (PrairieLearn, Campuswire, Ed) following the same `to_events` pattern
- Evaluation: timed "find your next 3 deadlines" task vs. individual platforms, plus a Google Forms SUS survey
