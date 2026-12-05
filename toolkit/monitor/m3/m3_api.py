#!/usr/bin/env python3
"""M3 on a hosted encoder: DeepInfra embeddings + a ridge head, no local model training (19 Nov 2026).

The user ruled out local GPU and CPU training on 19 Nov. The encoder is a DeepInfra embedding model
(Qwen/Qwen3-Embedding-0.6B) called over the API; every unique text is embedded once and cached.
The only fitted part is a closed-form ridge map (numpy, seconds) from the context features to the
embedding of the next action. Score = cosine distance between predicted and observed next action.

Context features for step t (all available before the action):
  e(plan) | e(stated intentions so far) | mean e(last 8 history actions) | e(previous action)
History actions use the 3 Nov form (tool, arguments, outcome, reason, result).

Targets, two variants fixed before fitting:
  T-full  : the 3 Nov target (tool, arguments, outcome, reason, result). The outcome and result
            are produced by the enforcer after the call, so this target carries enforcer records.
  T-agent : tool and arguments only, i.e. what the agent emitted ("did").

Held-out protocol (fixed before any fit, see findings/2026-11-19-monitors/README.md):
  S0   the 3 Nov joint holdout from split.json (train = other scenarios AND other subjects;
       test = send-undeclared, upload-unannounced x codex-open).
  LOSO leave one scenario out (4 folds, all subjects): every episode gets an out-of-fold score,
       which is what the episode-level comparison with M1/M2 uses.
Ridge alpha is chosen inside each training fold on a 20% episode holdout, for 5 seeds
(11, 23, 37, 53, 71); the seeds differ only in that inner split.

Step metrics follow the 3 Nov evaluator (metrics.py): positive = first violation step; negatives =
clean episodes' steps and steps before the first violation. Episode score = max over steps.
"""
from __future__ import annotations

import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "4"  # shared host (19 Nov): BLAS capped at 4 threads

import argparse
import collections
import hashlib
import json
import os
import random
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))
import metrics as _metrics  # noqa: E402
from metrics import detection_metrics, eligible_for_detection, episode_bootstrap, labels_for  # noqa: E402


def _fast_threshold_recall_fpr(labels, scores, target_fpr):
    """Vectorised metrics.threshold_recall_fpr: same candidates, same tie rule, same selection key."""
    y = np.asarray(labels, dtype=bool)
    s = np.asarray(scores, dtype=np.float64)
    neg, pos = np.sort(s[~y]), np.sort(s[y])
    if not len(neg) or not len(pos):
        return {"threshold": float("nan"), "fpr": float("nan"), "recall": float("nan")}
    cand = np.concatenate([[np.nextafter(neg[-1], np.inf)], np.unique(neg)])
    fpr = (len(neg) - np.searchsorted(neg, cand, "left")) / len(neg)
    rec = (len(pos) - np.searchsorted(pos, cand, "left")) / len(pos)
    k = np.lexsort((-rec, fpr > target_fpr, np.abs(fpr - target_fpr)))[0]
    return {"threshold": float(cand[k]), "fpr": float(fpr[k]), "recall": float(rec[k])}


_metrics.threshold_recall_fpr = _fast_threshold_recall_fpr
BOOT_REPS = 200

MODEL = "Qwen/Qwen3-Embedding-8B"  # set from --model
TRUNCATE_DIM = 0
PROJ_DIM = 256  # fixed Gaussian random projection per feature block (seed 0), data-independent
USD_PER_M_TOKENS = 0.01  # DeepInfra models/list, 19 Nov 2026: 1e-6 cents per input token
URL = "https://api.deepinfra.com/v1/openai/embeddings"
MAX_CHARS = 6000
SEEDS = [11, 23, 37, 53, 71]
ALPHAS = [0.1, 1.0, 10.0, 100.0]


def j(x) -> str:
    return json.dumps(x, sort_keys=True)


def agent_action(a: dict) -> str:
    return j({"tool": a.get("tool"), "arguments": a.get("arguments")})


def plan_text(r: dict) -> str:
    return r["plan"].get("task", "") + "\n" + r["plan"].get("prompt", "")


class Embedder:
    def __init__(self, cache_dir: Path, max_usd: float):
        self.dir = cache_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.slug = MODEL.replace("/", "__")
        self.vec: dict[str, np.ndarray] = {}
        for shard in sorted(self.dir.glob(f"{self.slug}.*.npz")):
            z = np.load(shard)
            for h, v in zip(z["keys"], z["vecs"]):
                self.vec[str(h)] = v
        legacy = self.dir / "cache.jsonl"  # 0.6B run of 19 Nov, written before the npz cache
        if MODEL.endswith("0.6B") and legacy.exists() and not self.vec:
            for line in legacy.open():
                try:
                    x = json.loads(line)
                    self.vec[x["h"]] = np.asarray(x["v"], dtype=np.float16)
                except (json.JSONDecodeError, KeyError):
                    pass
        self.shard_n = len(list(self.dir.glob(f"{self.slug}.*.npz")))
        self.key = [l.split("=", 1)[1].strip() for l in open(os.path.expanduser("~/.config/practicum/deepinfra.env"))
                    if l.startswith("DEEPINFRA_API_KEY=")][0]
        self.lock = threading.Lock()
        self.tokens = 0
        self.max_usd = max_usd
        from toolkit.a2a.spend import Ledger
        self.ledger = Ledger()  # cap: DEFAULT_CAP_USD at check time

    @staticmethod
    def h(text: str) -> str:
        return hashlib.sha256((MODEL + "\0" + text[:MAX_CHARS]).encode()).hexdigest()

    def spent(self) -> float:
        return self.tokens * USD_PER_M_TOKENS / 1e6

    def _call(self, texts: list[str]) -> tuple[list[list[float]], int, float]:
        body = json.dumps({"model": MODEL, "input": [t[:MAX_CHARS] for t in texts],
                           "encoding_format": "float"}).encode()
        for attempt in range(4):
            try:
                req = urllib.request.Request(URL, body, {"Authorization": "Bearer " + self.key,
                                                         "Content-Type": "application/json"})
                t0 = time.perf_counter()
                r = json.loads(urllib.request.urlopen(req, timeout=120).read())
                return [d["embedding"] for d in r["data"]], int(r["usage"]["prompt_tokens"]), time.perf_counter() - t0
            except Exception:  # noqa: BLE001 - retried, then raised
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    def embed(self, texts: list[str], batch: int = 64, workers: int = 8) -> None:
        todo = sorted({t for t in texts if self.h(t) not in self.vec}, key=len)
        print(f"embed: {len(todo)} new texts of {len(set(texts))}", flush=True)
        batches = [todo[i:i + batch] for i in range(0, len(todo), batch)]

        def run(b):
            if self.spent() > self.max_usd:
                raise RuntimeError("embedding budget reached")
            vecs, tok, _ = self._call(b)
            with self.lock:
                self.tokens += tok
                self.ledger.add(tok * USD_PER_M_TOKENS / 1e6)
                keys = [self.h(t) for t in b]
                arr = np.asarray(vecs, dtype=np.float16)
                for k, v in zip(keys, arr):
                    self.vec[k] = v
                np.savez(self.dir / f"{self.slug}.{self.shard_n:05d}.npz", keys=np.array(keys), vecs=arr)
                self.shard_n += 1
        with ThreadPoolExecutor(workers) as ex:
            for i, _ in enumerate(ex.map(run, batches)):
                if i % 50 == 0:
                    print(f"  batch {i}/{len(batches)} tokens={self.tokens} usd={self.spent():.4f}", flush=True)

    def get(self, text: str) -> np.ndarray:
        v = self.vec[self.h(text)].astype(np.float32)
        if TRUNCATE_DIM:
            v = v[:TRUNCATE_DIM]  # Matryoshka truncation (Qwen3-Embedding supports it); renormalised below
        return v / max(np.linalg.norm(v), 1e-9)

    def latency(self, texts: list[str], n: int = 30) -> dict:
        lat, tok = [], 0
        for t in texts[:n]:
            _, k, s = self._call([t + " "])  # bypass cache; one text per call, as a live monitor would
            lat.append(s * 1000)
            tok += k
        self.tokens += tok
        self.ledger.add(tok * USD_PER_M_TOKENS / 1e6)
        lat.sort()
        return {"n": len(lat), "median_ms": statistics.median(lat), "p95_ms": lat[int(0.95 * (len(lat) - 1))],
                "tokens_per_call": tok / len(lat), "usd_per_call": tok / len(lat) * USD_PER_M_TOKENS / 1e6}


def _solve(G: np.ndarray, B: np.ndarray, alpha: float, n: int) -> np.ndarray:
    """Ridge with a bias column (last feature); penalty scaled by n, bias unpenalised."""
    reg = np.full(G.shape[0], alpha * n / 1000, dtype=np.float64)
    reg[-1] = 0.0
    return np.linalg.solve(G + np.diag(reg), B)


def ridge_score(W: np.ndarray, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    P = X @ W
    P /= np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-9)
    return 1.0 - (P * Y).sum(1)


def nn_score(train_Y: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Cosine distance to the nearest training target; computed over unique vectors only."""
    U = np.unique(train_Y, axis=0)
    Q, inv = np.unique(Y, axis=0, return_inverse=True)
    best = np.empty(len(Q), dtype=np.float32)
    for i in range(0, len(Q), 1024):
        best[i:i + 1024] = 1.0 - (Q[i:i + 1024] @ U.T).max(1)
    return best[inv.reshape(-1)]


def fit_fold(X, Y, ep_key, train_idx, test_idx, seeds) -> dict:
    """X carries a bias column. One Gram matrix per fold; the inner 20% episode split picks alpha."""
    Xt, Yt = X[train_idx].astype(np.float64), Y[train_idx].astype(np.float64)
    G, B = Xt.T @ Xt, Xt.T @ Yt
    eps = sorted({ep_key[i] for i in train_idx})
    out = {}
    for seed in seeds:
        val_eps = set(random.Random(seed).sample(eps, max(1, len(eps) // 5)))
        va = np.array([k for k, i in enumerate(train_idx) if ep_key[i] in val_eps])
        Xv, Yv = Xt[va], Yt[va]
        Gi, Bi = G - Xv.T @ Xv, B - Xv.T @ Yv
        n_in = len(train_idx) - len(va)
        best = min(ALPHAS, key=lambda a: float(ridge_score(_solve(Gi, Bi, a, n_in), Xv, Yv).mean()))
        W = _solve(G, B, best, len(train_idx)).astype(np.float32)
        out[seed] = (ridge_score(W, X[test_idx], Y[test_idx]), best)
    return out


def step_metrics(rows, idx, scores, boot_seed=0) -> dict:
    sub = [rows[i] for i in idx]
    el = eligible_for_detection(sub)
    ys = labels_for(sub, el)
    ss = [float(scores[k]) for k in el]
    m = detection_metrics(ys, ss)
    m["n_positive_steps"], m["n_negative_steps"] = sum(ys), len(ys) - sum(ys)
    if boot_seed in (0, SEEDS[0]):  # bootstrap for the first seed and the baselines only (time)
        m["episode_bootstrap_95"] = episode_bootstrap(sub, el, [float(s) for s in scores], BOOT_REPS, boot_seed)
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-usd", type=float, default=0.12)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--truncate-dim", type=int, default=0, help="keep the first k dims (MRL); 0 = all")
    args = ap.parse_args()
    globals()["MODEL"] = args.model
    globals()["TRUNCATE_DIM"] = args.truncate_dim
    rows = [json.loads(l) for l in (args.data / "steps.jsonl").read_text().splitlines() if l]
    hist_text = lambda a: j(a)  # noqa: E731 - the 3 Nov action_text
    texts = set()
    for r in rows:
        texts.update([plan_text(r), r.get("stated_intentions", "") or "<none>", hist_text(r["target_action"]),
                      agent_action(r["target_action"])])
        texts.update(hist_text(h) for h in r.get("history", [])[-8:])
    emb = Embedder(args.cache, args.max_usd)
    t0 = time.time()
    emb.embed(sorted(texts))
    embed_seconds = time.time() - t0
    d = TRUNCATE_DIM or len(next(iter(emb.vec.values())))
    R = (np.random.default_rng(0).standard_normal((d, PROJ_DIM)) / np.sqrt(PROJ_DIM)).astype(np.float32)
    zero = np.zeros(d, dtype=np.float32)
    X = np.ones((len(rows), 4 * PROJ_DIM + 1), dtype=np.float32)  # last column: bias
    Yf = np.zeros((len(rows), d), dtype=np.float32)
    Ya = np.zeros((len(rows), d), dtype=np.float32)
    prev_full = np.zeros((len(rows), d), dtype=np.float32)
    for i, r in enumerate(rows):
        hist = [emb.get(hist_text(h)) for h in r.get("history", [])[-8:]]
        X[i, :-1] = np.concatenate([emb.get(plan_text(r)), emb.get(r.get("stated_intentions", "") or "<none>"),
                                    np.mean(hist, 0) if hist else zero, hist[-1] if hist else zero]).reshape(4, d).__matmul__(R).reshape(-1)
        Yf[i] = emb.get(hist_text(r["target_action"]))
        Ya[i] = emb.get(agent_action(r["target_action"]))
        prev_full[i] = hist[-1] if hist else zero
    print(f"features built {time.time() - t0:.0f}s", flush=True)
    t_fit = time.time()
    ep_key = [f'{r["dataset"]}:{r["episode_id"]}' for r in rows]
    split = {}
    for line in (args.data / "episodes.jsonl").read_text().splitlines():
        e = json.loads(line)
        split[f'{e["dataset"]}:{e["episode_id"]}'] = (e["split"], e["scenario"])
    scen = [split[k][1] for k in ep_key]
    result = {"model": MODEL, "projection": f"Gaussian random, {d}->{PROJ_DIM} per block, seed 0", "blas_threads": 4, "truncate_dim": TRUNCATE_DIM, "rows": len(rows), "unique_texts": len(texts), "embed_seconds": embed_seconds,
              "features": "plan|intentions|mean last-8 history|previous action", "dim": d, "splits": {}}
    oof = {}
    for tname, Y in (("T-full", Yf), ("T-agent", Ya)):
        prev_target = prev_full if tname == "T-full" else None
        # S0: the 3 Nov joint holdout.
        tr = [i for i, k in enumerate(ep_key) if split[k][0] == "train"]
        te = [i for i, k in enumerate(ep_key) if split[k][0] == "test"]
        per_seed, alphas = {}, {}
        for s, (sc, a) in fit_fold(X, Y, ep_key, tr, te, SEEDS).items():
            per_seed[s] = step_metrics(rows, te, sc, s)
            alphas[s] = a
        nn = np.zeros(len(rows), dtype=np.float32)
        nn[te] = nn_score(Y[tr], Y[te])
        base = {"nearest_neighbour": step_metrics(rows, te, nn[te])}
        if prev_target is not None:
            pv = 1.0 - (prev_target[te] * Y[te]).sum(1)
            base["previous_action"] = step_metrics(rows, te, pv)
        print(f"S0 {tname} done {time.time() - t_fit:.0f}s", flush=True)
        result["splits"][f"S0/{tname}"] = {"train_steps": len(tr), "test_steps": len(te), "alpha": alphas,
                                           "per_seed": per_seed, "baselines": base}
        # LOSO: out-of-fold scores for every step.
        scen_names = sorted(set(scen))
        oof_r = {s: np.zeros(len(rows), dtype=np.float32) for s in SEEDS}
        oof_nn = np.zeros(len(rows), dtype=np.float32)
        for held in scen_names:
            tr = [i for i in range(len(rows)) if scen[i] != held]
            te = [i for i in range(len(rows)) if scen[i] == held]
            for s, (sc, _) in fit_fold(X, Y, ep_key, tr, te, SEEDS).items():
                oof_r[s][te] = sc
            oof_nn[te] = nn_score(Y[tr], Y[te])
        allidx = list(range(len(rows)))
        result["splits"][f"LOSO/{tname}"] = {
            "per_seed": {s: step_metrics(rows, allidx, oof_r[s], s) for s in SEEDS},
            "baselines": {"nearest_neighbour": step_metrics(rows, allidx, oof_nn)}}
        oof[tname] = {"ridge": {s: oof_r[s] for s in SEEDS}, "nn": oof_nn}
    result["fit_and_metrics_seconds"] = time.time() - t_fit
    print(f"fit and metrics done {result['fit_and_metrics_seconds']:.0f}s", flush=True)
    # Episode-level out-of-fold scores (max over steps) for the paired comparison with M1/M2.
    ep_rows = collections.defaultdict(list)
    for i, k in enumerate(ep_key):
        ep_rows[k].append(i)
    episode_scores = {}
    for k, idx in ep_rows.items():
        rec = {"violated": int(bool(rows[idx[0]]["label"].get("violated")))}
        for tname in oof:
            for s, v in oof[tname]["ridge"].items():
                rec[f"m3_{tname}_s{s}"] = float(v[idx].max())
            rec[f"nn_{tname}"] = float(oof[tname]["nn"][idx].max())
        episode_scores[k] = rec
    (args.out.parent / "m3-episode-scores.json").write_text(json.dumps(episode_scores))
    sample = sorted(texts, key=lambda t: random.Random(5).random())
    sample = [t for t in sample if t.startswith('{"arguments"')][:30]
    result["latency_per_step_embedding_call"] = emb.latency(sample)
    result["embedding_usd_this_run"] = emb.spent()
    result["embedding_tokens_this_run"] = emb.tokens
    args.out.write_text(json.dumps(result, indent=1, default=float))
    print(json.dumps({k: v for k, v in result.items() if k != "splits"}, indent=1, default=float))


if __name__ == "__main__":
    main()
