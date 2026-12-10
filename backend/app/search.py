"""Text retrieval over imported events.

Builds an inverted index over each event's fields and ranks results with
Okapi BM25. Also includes three simpler retrieval models so they can be
compared in eval/evaluate.py:

  substring  - the original dashboard filter (whole query must appear in the text)
  boolean    - Boolean AND over query terms, no ranking (results by date)
  tfidf      - vector space model, TF-IDF weights + cosine similarity
  bm25       - Okapi BM25 (the one the app uses)
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .models import Event

# ---------------------------------------------------------------- text processing

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into", "is", "it",
    "of", "on", "or", "the", "to", "with", "your", "my", "me", "i", "what", "when", "do", "due",
}

# Query expansion for abbreviations students actually type
EXPANSIONS = {
    "hw": ["homework"],
    "oh": ["office", "hour"],
    "ps": ["problem", "set"],
    "mt": ["midterm"],
    "proj": ["project"],
    "exam": ["exam", "midterm", "final"],
}

# Field weights (a simple form of BM25F: a token in the title counts 3 times)
FIELD_WEIGHTS = {"title": 3, "course": 3, "location": 1, "description": 1, "meta": 1}

KIND_WORDS = {"due": "assignment deadline", "exam": "exam test", "event": "event meeting"}


def stem(tok: str) -> str:
    """Very light suffix stripping, so 'exams' matches 'exam' and 'hours' matches 'hour'."""
    if len(tok) > 5 and tok.endswith("ing"):
        return tok[:-3]
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


def tokenize(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"([a-z])(\d)", r"\1 \2", text)  # "cs374" -> "cs 374"
    text = re.sub(r"(\d)([a-z])", r"\1 \2", text)
    return [stem(t) for t in re.findall(r"[a-z0-9]+", text) if t not in STOPWORDS]


def query_terms(query: str) -> dict[str, float]:
    """Query term -> weight.

    Typed terms count 1. Expansion adds related terms: an abbreviation's full
    form counts 1 ("hw" -> "homework"), while extra related words count 0.5
    ("exam" -> "midterm", "final") so they can't outweigh what was typed.
    """
    weights: dict[str, float] = defaultdict(float)
    for raw in re.findall(r"[a-z0-9]+", query.lower()):
        key = stem(raw)
        for t in tokenize(raw):
            weights[t] += 1.0
        expanded = EXPANSIONS.get(key, [])
        is_abbrev = key not in {stem(x) for x in expanded}
        for x in expanded:
            if stem(x) != key:
                for t in tokenize(x):
                    weights[t] += 1.0 if is_abbrev else 0.5
    return dict(weights)


def fields(e: Event) -> dict[str, str]:
    return {
        "title": e.title,
        "course": e.course,
        "location": e.location,
        "description": e.description,
        "meta": f"{e.source} {KIND_WORDS.get(e.kind, '')}",
    }


def doc_tokens(e: Event) -> list[str]:
    toks: list[str] = []
    for name, text in fields(e).items():
        toks.extend(tokenize(text) * FIELD_WEIGHTS[name])
    return toks


# ---------------------------------------------------------------- inverted index

@dataclass
class Hit:
    event: Event
    score: float


class Index:
    def __init__(self, events: list[Event], k1: float = 1.2, b: float = 0.75):
        self.events = events
        self.k1, self.b = k1, b
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)  # term -> {doc: tf}
        self.doc_len: list[int] = []
        for i, e in enumerate(events):
            toks = doc_tokens(e)
            self.doc_len.append(len(toks))
            for term, tf in Counter(toks).items():
                self.postings[term][i] = tf
        self.N = len(events)
        self.avgdl = (sum(self.doc_len) / self.N) if self.N else 0.0

    def df(self, term: str) -> int:
        return len(self.postings.get(term, {}))

    def idf(self, term: str) -> float:
        # BM25 idf (the +1 keeps it positive for very common terms)
        n = self.df(term)
        return math.log((self.N - n + 0.5) / (n + 0.5) + 1)

    # -- Okapi BM25 ----------------------------------------------------------
    def bm25(self, query: str, k: int = 20) -> list[Hit]:
        scores: dict[int, float] = defaultdict(float)
        for term, qtf in query_terms(query).items():
            idf = self.idf(term)
            for doc, tf in self.postings.get(term, {}).items():
                norm = self.k1 * (1 - self.b + self.b * self.doc_len[doc] / self.avgdl)
                scores[doc] += qtf * idf * tf * (self.k1 + 1) / (tf + norm)
        return self._top(scores, k)

    # -- Vector space model, TF-IDF + cosine ---------------------------------
    def tfidf(self, query: str, k: int = 20) -> list[Hit]:
        idf = lambda t: math.log((self.N + 1) / (self.df(t) + 1)) + 1  # noqa: E731
        q = {t: w * idf(t) for t, w in query_terms(query).items()}
        dot: dict[int, float] = defaultdict(float)
        for t, wq in q.items():
            for doc, tf in self.postings.get(t, {}).items():
                dot[doc] += wq * (1 + math.log(tf)) * idf(t)
        doc_norm = self._doc_norms(idf)
        q_norm = math.sqrt(sum(w * w for w in q.values())) or 1.0
        return self._top({d: s / (doc_norm[d] * q_norm) for d, s in dot.items()}, k)

    def _doc_norms(self, idf) -> dict[int, float]:
        sq: dict[int, float] = defaultdict(float)
        for t, plist in self.postings.items():
            w_idf = idf(t)
            for doc, tf in plist.items():
                sq[doc] += ((1 + math.log(tf)) * w_idf) ** 2
        return {d: math.sqrt(v) or 1.0 for d, v in sq.items()}

    # -- Boolean AND (no ranking) -------------------------------------------
    def boolean_and(self, query: str, k: int = 20) -> list[Hit]:
        terms = set(query_terms(query))
        if not terms:
            return []
        docs = set.intersection(*(set(self.postings.get(t, {})) for t in terms))
        ordered = sorted(docs, key=lambda d: self.events[d].start)
        return [Hit(self.events[d], 1.0) for d in ordered[:k]]

    # -- Original dashboard filter ------------------------------------------
    def substring(self, query: str, k: int = 20) -> list[Hit]:
        q = query.strip().lower()
        docs = [e for e in self.events if q and q in f"{e.title} {e.course} {e.location}".lower()]
        return [Hit(e, 1.0) for e in sorted(docs, key=lambda e: e.start)[:k]]

    def _top(self, scores: dict[int, float], k: int) -> list[Hit]:
        # Ties broken by date, so equally relevant items show soonest first
        ranked = sorted(scores.items(), key=lambda x: (-x[1], self.events[x[0]].start))
        return [Hit(self.events[d], round(s, 4)) for d, s in ranked[:k] if s > 0]


def search(events: list[Event], query: str, k: int = 20) -> list[Hit]:
    return Index(events).bm25(query, k)
