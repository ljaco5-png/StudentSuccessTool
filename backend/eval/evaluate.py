"""Compare retrieval models on the sample data.

Run from backend/:   python -m eval.evaluate
Writes eval/results.md and prints a summary table.
"""
import json
from pathlib import Path
from statistics import mean

from app.metrics import average_precision, ndcg_at, precision_at, recall_at, reciprocal_rank
from app.sample import sample_events
from app.search import Index

HERE = Path(__file__).resolve().parent
SYSTEMS = {
    "Substring filter (original)": "substring",
    "Boolean AND": "boolean_and",
    "TF-IDF + cosine (VSM)": "tfidf",
    "BM25 (used by the app)": "bm25",
}
MEASURES = {
    "P@3": lambda r, q: precision_at(r, q, 3),
    "R@5": lambda r, q: recall_at(r, q, 5),
    "MAP": average_precision,
    "MRR": reciprocal_rank,
    "nDCG@5": lambda r, q: ndcg_at(r, q, 5),
}


def run(write: bool = True):
    events = [e for s in ("canvas", "gradescope", "outlook") for e in sample_events(s)]
    index = Index(events)
    queries = json.loads((HERE / "queries.json").read_text())["queries"]
    titles = {e.id: e.title for e in events}

    summary, per_query = {}, {}
    for name, method in SYSTEMS.items():
        rows = []
        for q in queries:
            ranked = [h.event.id for h in getattr(index, method)(q["query"], k=10)]
            rows.append({m: f(ranked, q["relevant"]) for m, f in MEASURES.items()} | {"ranked": ranked})
        summary[name] = {m: mean(r[m] for r in rows) for m in MEASURES}
        summary[name]["No results"] = sum(1 for r in rows if not r["ranked"])
        per_query[name] = rows

    cols = list(MEASURES) + ["No results"]
    fmt = lambda v: str(v) if isinstance(v, int) else f"{v:.3f}"  # noqa: E731
    lines = [
        "# Search evaluation",
        "",
        f"{len(events)} sample items (Canvas, Gradescope, Outlook), {len(queries)} queries with graded",
        "relevance judgments in `eval/queries.json`. Each system returns its top 10.",
        "",
        "| System | " + " | ".join(cols) + " |",
        "|---|" + "---|" * len(cols),
    ]
    lines += [f"| {n} | " + " | ".join(fmt(s[c]) for c in cols) + " |" for n, s in summary.items()]
    lines += [
        "",
        "P@3 = precision in the top 3, R@5 = recall in the top 5, MAP = mean average precision,",
        "MRR = mean reciprocal rank, nDCG@5 uses graded relevance (2 = highly, 1 = partially relevant).",
        "\"No results\" = queries for which the system returned nothing.",
        "",
        "## BM25 per query",
        "",
        "| Query | nDCG@5 | AP | Top 3 results |",
        "|---|---|---|---|",
    ]
    for q, r in zip(queries, per_query["BM25 (used by the app)"]):
        top = "; ".join(titles[d] for d in r["ranked"][:3]) or "(none)"
        lines.append(f"| {q['query']} | {r['nDCG@5']:.3f} | {r['MAP']:.3f} | {top} |")

    if not write:
        return summary
    (HERE / "results.md").write_text("\n".join(lines) + "\n")

    width = max(map(len, SYSTEMS))
    print(f"{'System':<{width}}  " + "  ".join(f"{c:>10}" for c in cols))
    for n, s in summary.items():
        print(f"{n:<{width}}  " + "  ".join(f"{fmt(s[c]):>10}" for c in cols))
    print(f"\nWrote {HERE / 'results.md'}")
    return summary


if __name__ == "__main__":
    run()
