"""Standard ranked-retrieval evaluation measures.

`ranked` is the list of returned doc ids in rank order.
`qrels` maps doc id -> graded relevance (2 = highly, 1 = partially; missing = 0).
A doc counts as relevant for the binary measures if its grade is > 0.
"""
import math


def precision_at(ranked: list[str], qrels: dict[str, int], k: int) -> float:
    return sum(1 for d in ranked[:k] if qrels.get(d, 0) > 0) / k


def recall_at(ranked: list[str], qrels: dict[str, int], k: int) -> float:
    rel = [d for d, g in qrels.items() if g > 0]
    return sum(1 for d in ranked[:k] if qrels.get(d, 0) > 0) / len(rel) if rel else 0.0


def average_precision(ranked: list[str], qrels: dict[str, int]) -> float:
    rel_total = sum(1 for g in qrels.values() if g > 0)
    hits, total = 0, 0.0
    for i, d in enumerate(ranked, start=1):
        if qrels.get(d, 0) > 0:
            hits += 1
            total += hits / i
    return total / rel_total if rel_total else 0.0


def reciprocal_rank(ranked: list[str], qrels: dict[str, int]) -> float:
    for i, d in enumerate(ranked, start=1):
        if qrels.get(d, 0) > 0:
            return 1 / i
    return 0.0


def ndcg_at(ranked: list[str], qrels: dict[str, int], k: int) -> float:
    def dcg(gains: list[int]) -> float:
        return sum((2**g - 1) / math.log2(i + 1) for i, g in enumerate(gains, start=1))

    actual = dcg([qrels.get(d, 0) for d in ranked[:k]])
    ideal = dcg(sorted(qrels.values(), reverse=True)[:k])
    return actual / ideal if ideal else 0.0
