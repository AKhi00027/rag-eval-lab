"""Offline retrieval experiment and independent extractive answer audit."""
from collections import Counter
import argparse
import json
from math import log
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
K = 2
STOP = set("a am an and are at be can do does for how i if in is it my of on should the to what when where which you".split())
ALIASES = {
    "cancelled": "cancel", "cancellation": "cancel", "charge": "fee",
    "collecting": "pickup", "collection": "pickup", "held": "hold",
    "hire": "rental", "identification": "id", "lenses": "lens",
    "overdue": "late", "penalty": "fee", "post": "courier",
    "prolong": "extension", "reservation": "booking", "returned": "return",
    "returns": "return", "shop": "store",
}


def tokens(text, expand):
    words = set(re.findall(r"[a-z0-9]+", text.lower())) - STOP
    return {ALIASES.get(w, w) for w in words} if expand else words


class Search:
    """The index has no access to query IDs, relevance labels or answers."""

    def __init__(self, docs, improved):
        self.improved = improved
        self.index = {}
        counts = Counter()
        for key, doc in docs.items():
            title = tokens(doc["title"], improved)
            words = title | tokens(doc["text"], improved)
            self.index[key] = title, words
            counts.update(words)
        self.idf = {w: 1 + log((1 + len(docs)) / (1 + n)) for w, n in counts.items()}

    def rank(self, question, k=K):
        if k < 1:
            raise ValueError("k must be positive")
        query = tokens(question, self.improved)
        scores = []
        for key, (title, words) in self.index.items():
            matched = query & words
            if len(matched) < (2 if self.improved else 1):
                continue
            score = len(matched)
            if self.improved:
                score = sum(self.idf[w] * (2 if w in title else 1) for w in sorted(matched))
            scores.append((-score, key))
        return [key for _, key in sorted(scores)[:k]]


def retrieval_metrics(cases, ranks, k=K):
    """Average recall within each answerable query, then across queries."""
    if k < 1:
        raise ValueError("k must be positive")
    counts = Counter()
    for case in cases:
        expected = set(case["relevant"])
        hits = ranks[case["id"]][:k]
        if not expected:
            counts["negative"] += 1
            counts["empty"] += not hits
            continue
        counts["answerable"] += 1
        counts["recall"] += len(expected.intersection(hits)) / len(expected)
        counts["complete"] += expected.issubset(hits)
        counts["rr"] += next((1 / pos for pos, key in enumerate(hits, 1) if key in expected), 0)
    for name in ("recall", "rr"):
        counts[name] = counts[name] / counts["answerable"] if counts["answerable"] else None
    return counts


def audit(docs, relevant, retrieved, answer):
    """Check quotes against the full catalogue before considering retrieval."""
    target = set(relevant)
    if answer is None:
        if not target:
            return "correct abstention", []
        return ("unused evidence" if target.issubset(retrieved) else "abstained after miss"), []

    sources, labels = set(), []
    for item in answer:
        source, claim = item["source"], item["claim"]
        sources.add(source)
        if claim != docs.get(source, {}).get("text"):
            status = "wrong citation" if any(d["text"] == claim for d in docs.values()) else "unsupported"
        elif source not in target:
            status = "off topic"
        elif source not in retrieved:
            status = "source missed"
        else:
            status = "supported"
        labels.append(status)
    errors = sorted(set(labels) - {"supported"})
    outcome = ", ".join(errors) if errors else ("complete" if target == sources else "partial")
    return outcome, labels


def load():
    def read(name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    docs, cases, answers = map(read, ("policies.json", "cases.json", "answers.json"))
    ids = {case["id"] for case in cases}
    if not cases or len(ids) != len(cases) or ids != set(answers):
        raise ValueError("Each case needs a unique ID and a matching answer or explicit null")
    for case in cases:
        relevant = case["relevant"]
        if not isinstance(relevant, list) or len(set(relevant)) != len(relevant) or set(relevant) - docs.keys():
            raise ValueError("Invalid relevance labels for " + case["id"])
        answer = answers[case["id"]]
        if answer is not None and (not isinstance(answer, list) or not answer or any(
                not isinstance(item, dict) or not all(isinstance(item.get(f), str) and item[f].strip()
                                                      for f in ("claim", "source")) for item in answer)):
            raise ValueError("Expected claims or explicit null for " + case["id"])
    return docs, cases, answers


def report(docs, cases, answers, k=K):
    def fmt(value):
        return "n/a" if value is None else f"{value:.3f}"

    def ratio(count, total):
        return f"{count}/{total}" if total else "n/a"

    def keys(values):
        return ", ".join(values) or "∅"

    lines = [
        "# Camera rental support | Retrieval evaluation", "",
        "Synthetic questions, hand-labelled policies and fixed replies. No model or live service was used.", "",
        f"## Search quality at k = {k}", "",
        f"| Search | Macro Recall@{k} | MRR@{k} | All required sources found | Empty on unanswerable |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    answerable = sum(bool(c["relevant"]) for c in cases)
    negative = len(cases) - answerable
    rankings = {}
    for name, improved in (("Overlap", False), ("Weighted", True)):
        engine = Search(docs, improved)
        ranks = {c["id"]: engine.rank(c["question"], k) for c in cases}
        rankings[name] = ranks
        m = retrieval_metrics(cases, ranks, k)
        lines.append(f"| {name} | {fmt(m['recall'])} | {fmt(m['rr'])} | "
                     f"{ratio(m['complete'], answerable)} | {ratio(m['empty'], negative)} |")

    outcomes, claims, rows = Counter(), Counter(), []
    for case in cases:
        qid, target = case["id"], case["relevant"]
        hits = rankings["Weighted"][qid]
        result, labels = audit(docs, target, hits, answers[qid])
        outcomes[result] += 1
        claims.update(labels)
        rows.append(f"| {qid} | {keys(target)} | {keys(rankings['Overlap'][qid])} | "
                    f"{keys(hits)} | {result} |")

    correct = outcomes["correct abstention"]
    total = claims.total()
    exact = total - claims["wrong citation"] - claims["unsupported"]
    lines += [
        "", "Recall and reciprocal rank average over answerable questions only. "
        "Empty results are tracked separately on questions outside the policies.", "",
        "## Fixed replies checked against weighted retrieval", "",
        f"- {ratio(exact, total)} claims exactly match their cited policy. "
        f"{ratio(claims['supported'], total)} also cite a relevant source in the retrieved set.",
        f"- {ratio(outcomes['complete'], answerable)} answerable questions have complete cited answers. "
        f"{ratio(correct, negative)} unanswerable questions get an explicit abstention.",
        "", "## Evidence by question", "",
        "Source IDs appear in rank order. ∅ means no source. The last column grades the fixed reply "
        "using only the weighted run for retrieval context.", "",
        "| ID | Required | Overlap | Weighted | Reply audit |", "| --- | --- | --- | --- | --- |",
        *rows, "",
        "[Questions](cases.json) · [Policies](policies.json) · [Replies](answers.json) · [Method](README.md)", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=K, help="maximum policies per query")
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be positive")
    print(report(*load(), args.k), end="")
