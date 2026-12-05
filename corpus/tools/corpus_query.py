#!/usr/bin/env python3
"""Query a corpus index built by corpus_build.py (hybrid dense + BM25, reciprocal-rank fused).

  python corpus_query.py <index_dir> "question one" ["question two" ...] [-k 6] [--source <stem>]
                         [--mode hybrid|dense|bm25] [--full] [--json]
  python corpus_query.py <index_dir> --chunk <stem>#<n> [--neighbors 1]
  python corpus_query.py <index_dir> --sources

Several queries in one call amortize the embedding-model load. Every hit prints a citation
tag [<stem>#<n> | heading path | p.N] to paste next to the claim it supports. BM25 mode needs
only the standard library; dense/hybrid need numpy + sentence-transformers and an index built
with an embedder (otherwise the query silently runs in bm25 mode).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


class Index:
    def __init__(self, index_dir: str):
        d = Path(index_dir)
        self.manifest = json.loads((d / "manifest.json").read_text())
        self.chunks = [json.loads(l) for l in (d / "chunks.jsonl").read_text().splitlines() if l.strip()]
        self.by_id = {c["chunk_id"]: i for i, c in enumerate(self.chunks)}
        self.bm25 = json.loads((d / "bm25.json").read_text())
        self.avgdl = sum(self.bm25["doc_len"]) / max(1, self.bm25["n_docs"])
        self.emb = None
        self._model = None
        if (d / "embeddings.npy").exists() and self.manifest.get("embed_model"):
            try:
                import numpy as np
                self.emb = np.load(d / "embeddings.npy")
            except ImportError:
                self.emb = None

    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.manifest["embed_model"])
        return self._model

    def bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[float]:
        bm = self.bm25
        n = bm["n_docs"]
        scores = [0.0] * n
        for term in set(tokenize(query)):
            df = bm["df"].get(term)
            if not df:
                continue
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for i, tf_map in enumerate(bm["doc_tf"]):
                tf = tf_map.get(term)
                if tf:
                    dl = bm["doc_len"][i]
                    scores[i] += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / self.avgdl))
        return scores

    def dense_scores(self, query: str) -> list[float]:
        q = self.model().encode([query], normalize_embeddings=True, convert_to_numpy=True)[0]
        return (self.emb @ q).tolist()

    @staticmethod
    def rrf(rankings: list[list[float]], n: int, k: int = 60) -> list[float]:
        fused = [0.0] * n
        for scores in rankings:
            order = sorted(range(n), key=lambda i: -scores[i])[:200]
            for rank, idx in enumerate(order):
                fused[idx] += 1.0 / (k + rank + 1)
        return fused

    def search(self, query: str, k: int, source: str | None, mode: str) -> list[dict]:
        if mode != "bm25" and self.emb is None:
            mode = "bm25"
        try:
            if mode == "bm25":
                scores = self.bm25_scores(query)
            elif mode == "dense":
                scores = self.dense_scores(query)
            else:
                scores = self.rrf([self.dense_scores(query), self.bm25_scores(query)], len(self.chunks))
        except ImportError:
            scores = self.bm25_scores(query)
        candidates = [i for i in range(len(self.chunks)) if scores[i] > 0 and (not source or self.chunks[i]["source"] == source)]
        candidates.sort(key=lambda i: -scores[i])
        return [self.fmt(i, scores[i]) for i in candidates[:k]]

    def fmt(self, i: int, score: float) -> dict:
        c = self.chunks[i]
        return {"score": round(float(score), 4), "chunk_id": c["chunk_id"], "source": c["source"],
                "headings": c["headings"], "pages": c["pages"], "text": c["text"]}

    def neighbors(self, chunk_id: str, n: int) -> list[dict]:
        i = self.by_id.get(chunk_id)
        if i is None:
            sys.exit(f"unknown chunk id {chunk_id}")
        src = self.chunks[i]["source"]
        return [self.fmt(j, 1.0) for j in range(max(0, i - n), min(len(self.chunks), i + n + 1))
                if self.chunks[j]["source"] == src]


def show(hit: dict, full: bool) -> None:
    section = " > ".join(hit["headings"]) or "(no heading)"
    pages = ",".join(str(p) for p in hit["pages"]) or "?"
    print(f"[{hit['chunk_id']} | {section} | p.{pages}]  score={hit['score']}")
    text = hit["text"].strip()
    print(text if full or len(text) <= 700 else text[:700] + "…")
    print("-" * 100)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("index_dir")
    ap.add_argument("queries", nargs="*")
    ap.add_argument("-k", type=int, default=6)
    ap.add_argument("--source", help="restrict to one source stem")
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "dense", "bm25"])
    ap.add_argument("--chunk", help="fetch one chunk by id")
    ap.add_argument("--neighbors", type=int, default=0)
    ap.add_argument("--sources", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    idx = Index(a.index_dir)
    if a.sources:
        for stem, path in idx.manifest["sources"].items():
            print(f"{stem}\t{path}")
        return
    if a.chunk:
        hits = idx.neighbors(a.chunk, a.neighbors)
        print(json.dumps(hits, indent=2)) if a.json else [show(h, True) for h in hits]
        return
    if not a.queries:
        ap.error("give one or more queries, --chunk, or --sources")
    results = {q: idx.search(q, a.k, a.source, a.mode) for q in a.queries}
    if a.json:
        print(json.dumps(results, indent=2))
        return
    for q, hits in results.items():
        if len(a.queries) > 1:
            print(f"\n=== {q} ===")
        if not hits:
            print("(no hits)")
        for h in hits:
            show(h, a.full)


if __name__ == "__main__":
    main()
