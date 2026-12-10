"""Tests for text processing, the retrieval models and the evaluation measures."""
import math

import pytest

from app.metrics import average_precision, ndcg_at, precision_at, recall_at, reciprocal_rank
from app.sample import sample_events
from app.search import Index, query_terms, stem, tokenize


@pytest.fixture(scope="module")
def index():
    return Index([e for s in ("canvas", "gradescope", "outlook") for e in sample_events(s)])


def titles(hits):
    return [h.event.title for h in hits]


# ---------- text processing ----------

def test_tokenize_lowercases_splits_and_drops_stopwords():
    assert tokenize("The MP for CS341!") == ["mp", "cs", "341"]


def test_stemming():
    assert stem("exams") == "exam" and stem("hours") == "hour" and stem("class") == "class"


def test_query_expansion_weights():
    assert query_terms("hw")["homework"] == 1.0          # abbreviation: full weight
    q = query_terms("exam")
    assert q["exam"] == 1.0 and q["midterm"] == 0.5        # related words: half weight


# ---------- inverted index ----------

def test_inverted_index_postings(index):
    malloc_docs = {index.events[d].title for d in index.postings["malloc"]}
    assert {"MP 6: Malloc", "MP 6 code review", "CS 341 office hours"} <= malloc_docs
    assert index.df("malloc") == len(index.postings["malloc"])


def test_rare_terms_have_higher_idf(index):
    assert index.idf("turing") > index.idf("374")


# ---------- BM25 ----------

def test_bm25_ranks_best_match_first(index):
    assert titles(index.bm25("office hours"))[0] == "CS 341 office hours"
    assert titles(index.bm25("tcp sockets"))[0] == "Lab 12: Networking"


def test_bm25_uses_description_text(index):
    # "turing" appears only in Homework 12's description
    assert titles(index.bm25("turing machines")) == ["Homework 12"]


def test_bm25_expands_abbreviations(index):
    assert set(titles(index.bm25("hw"))) == {"Homework 10", "Homework 11", "Homework 12"}


def test_bm25_scores_are_descending(index):
    scores = [h.score for h in index.bm25("dynamic programming midterm")]
    assert scores == sorted(scores, reverse=True) and scores[0] > 0


def test_bm25_no_match_and_empty_query(index):
    assert index.bm25("zzzz") == [] and index.bm25("") == [] and index.bm25("the") == []


def test_bm25_length_normalization():
    """With equal term frequency, the shorter document should score higher."""
    from app.models import Event
    from datetime import datetime, timezone

    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    short = Event(id="a", source="canvas", title="malloc", start=t)
    long = Event(id="b", source="canvas", title="malloc", description="lots of other words " * 10, start=t)
    assert titles(Index([short, long]).bm25("malloc"))[0] == short.title


# ---------- baselines ----------

def test_substring_baseline_fails_on_multiword_queries(index):
    assert index.substring("networking lab") == []
    assert index.bm25("networking lab")


def test_boolean_and_requires_every_term(index):
    hits = index.boolean_and("dynamic programming")
    assert hits and all("dynamic" in h.event.description.lower() for h in hits)


def test_tfidf_returns_cosine_scores(index):
    hits = index.tfidf("malloc")
    assert hits and all(0 < h.score <= 1.0001 for h in hits)


# ---------- metrics ----------

RANKED = ["a", "x", "b", "y"]
QRELS = {"a": 2, "b": 1, "c": 2}


def test_precision_and_recall():
    assert precision_at(RANKED, QRELS, 2) == 0.5
    assert recall_at(RANKED, QRELS, 4) == pytest.approx(2 / 3)


def test_average_precision_and_mrr():
    assert average_precision(RANKED, QRELS) == pytest.approx((1 / 1 + 2 / 3) / 3)
    assert reciprocal_rank(["x", "a"], QRELS) == 0.5
    assert reciprocal_rank(["x"], QRELS) == 0.0


def test_ndcg():
    assert ndcg_at(["a", "c", "b"], QRELS, 3) == pytest.approx(1.0)
    dcg = 3 + 1 / math.log2(4)
    idcg = 3 + 3 / math.log2(3) + 1 / math.log2(4)
    assert ndcg_at(RANKED, QRELS, 3) == pytest.approx(dcg / idcg)


# ---------- API + evaluation ----------

def test_search_endpoint(client):
    client.post("/api/sample/all")
    hits = client.get("/api/search", params={"q": "malloc"}).json()
    assert hits[0]["event"]["title"] == "MP 6: Malloc" and hits[0]["score"] > 0


def test_bm25_beats_original_filter_in_evaluation():
    from eval.evaluate import run

    s = run(write=False)
    assert s["BM25 (used by the app)"]["nDCG@5"] > s["Substring filter (original)"]["nDCG@5"]
    assert s["BM25 (used by the app)"]["nDCG@5"] > 0.8
