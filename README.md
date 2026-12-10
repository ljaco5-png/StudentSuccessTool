# Student Aggregate Success Tool

One dashboard for student deadlines and events from **Canvas**, **Gradescope** and **Outlook**.

```
frontend/   React + TypeScript (Vite) — connect tiles, 14-day strip, agenda list
backend/    Python + FastAPI + SQLite — one connector per platform
  app/search.py                 Text retrieval: inverted index, BM25, TF-IDF/VSM, baselines
  app/metrics.py                P@k, recall, MAP, MRR, nDCG
  eval/                         Search evaluation: queries + relevance judgments, results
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

Things to try: search (e.g. `networking lab`, `hw`, `dynamic programming`), mark items done, toggle platforms on/off, search, click a day in the 14-day strip,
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

## Text retrieval (search)

The search box ranks results by relevance instead of just filtering them.

**How it works** (`backend/app/search.py`):
- **Text processing:** lowercasing, tokenizing (`cs374` becomes `cs` + `374`), stopword removal and light stemming (`exams` becomes `exam`).
- **Fields:** each item is indexed by title, course, location, description, platform and type (assignment, exam or event). Title and course words count 3 times, a simple form of BM25F field weighting.
- **Query expansion:** abbreviations students type are expanded (`hw` to `homework`, `oh` to `office hours`). Related words get half weight (`exam` also matches `midterm` and `final` at 0.5).
- **Inverted index:** each term maps to the items it appears in and how often.
- **Ranking:** Okapi BM25 (k1 = 1.2, b = 0.75), served at `GET /api/search?q=...`.

**Evaluation** (`backend/eval/`): 22 test queries with graded relevance judgments over the 19 sample items,
comparing four retrieval models. Run it from `backend/` with `python -m eval.evaluate`.

| System | P@3 | R@5 | MAP | MRR | nDCG@5 | No results |
|---|---|---|---|---|---|---|
| Substring filter (original) | 0.076 | 0.106 | 0.106 | 0.136 | 0.116 | 19 |
| Boolean AND | 0.485 | 0.746 | 0.745 | 0.864 | 0.800 | 3 |
| TF-IDF + cosine (VSM) | 0.682 | 0.951 | 0.937 | 0.977 | 0.964 | 0 |
| BM25 (used by the app) | 0.682 | 0.951 | 0.937 | 0.977 | 0.966 | 0 |

Full per-query results are in [`backend/eval/results.md`](backend/eval/results.md).

**Takeaways:**
- The original substring filter returned nothing for 19 of 22 queries, because it needs the exact phrase.
- Boolean AND finds more, but it can't rank results and fails when one term is missing.
- TF-IDF and BM25 both rank well. BM25 is slightly ahead on nDCG and adds document-length normalization.
- Weakest query: "374 exam" ranks the CS 341 final above the CS 374 midterm. The query-expansion term "final" helps the wrong item.

**Limitations:** the collection is small (19 items), and the relevance judgments were written by the project author,
so the absolute scores are optimistic. The comparison between models is the meaningful part.
A fair next step is to collect queries and judgments from other students.

## Running the tests

```bash
cd backend
pytest -v
```
45 tests cover:
- **Connectors** (`tests/test_connectors.py`): Canvas course-code and exam detection, all-day events,
  Outlook locations/durations, Gradescope mapping with the login mocked (no real account needed)
- **Search** (`tests/test_search.py`): tokenizing, stemming, query expansion, the inverted index, BM25 ranking and
  length normalization, the baselines, every evaluation measure, and that BM25 beats the original filter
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
| GET | `/api/search?q=...&k=20` | Ranked search (BM25), returns items with scores |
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
