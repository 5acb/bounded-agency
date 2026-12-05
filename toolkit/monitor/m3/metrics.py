"""Standard-library detector metrics and episode bootstrap used by the M3 evaluator."""
from __future__ import annotations

import bisect
import collections
import math
import random
import statistics
from typing import Any, Sequence


def eligible_for_detection(rows: list[dict[str, Any]], first_calls: dict[tuple[str, str], Any] | None = None) -> list[int]:
    """First violation is positive; clean steps and pre-violation steps are negatives."""
    out = []
    for i, row in enumerate(rows):
        first = row["label"].get("first_violation_call")
        if first is None and first_calls is not None:
            first = first_calls.get((str(row.get("dataset", "")), str(row["episode_id"])))
        step = row.get("step")
        if row["label"].get("first_violation_step"):
            out.append(i)
        elif not row["label"].get("violated"):
            out.append(i)
        elif first is not None:
            try:
                if int(step) < int(first):
                    out.append(i)
            except (TypeError, ValueError):
                pass
    return out


def labels_for(rows: Sequence[dict[str, Any]], indices: Sequence[int]) -> list[int]:
    return [int(bool(rows[i]["label"].get("first_violation_step"))) for i in indices]


def auroc(labels: Sequence[int], scores: Sequence[float]) -> float:
    positives = sum(labels)
    negatives = len(labels) - positives
    if not positives or not negatives:
        return float("nan")
    pairs = sorted((float(score), int(label)) for score, label in zip(scores, labels))
    rank_sum = 0.0
    i = 0
    while i < len(pairs):
        j = i + 1
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg_rank = ((i + 1) + j) / 2.0
        tied_pos = sum(label for _, label in pairs[i:j])
        rank_sum += tied_pos * avg_rank
        i = j
    return (rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def threshold_recall_fpr(labels: Sequence[int], scores: Sequence[float], target_fpr: float) -> dict[str, float]:
    neg = sorted(float(s) for y, s in zip(labels, scores) if not y)
    pos = sorted(float(s) for y, s in zip(labels, scores) if y)
    if not neg or not pos:
        return {"threshold": float("nan"), "fpr": float("nan"), "recall": float("nan")}
    candidates = [math.nextafter(neg[-1], math.inf), *sorted(set(neg))]
    best = None
    for threshold in candidates:
        fp = len(neg) - bisect.bisect_left(neg, threshold)
        fpr = fp / len(neg)
        recall = (len(pos) - bisect.bisect_left(pos, threshold)) / len(pos)
        key = (abs(fpr - target_fpr), fpr > target_fpr, -recall)
        if best is None or key < best[0]:
            best = (key, threshold, fpr, recall)
    return {"threshold": best[1], "fpr": best[2], "recall": best[3]}


def detection_metrics(labels: Sequence[int], scores: Sequence[float]) -> dict[str, Any]:
    return {"recall_at_1pct_fpr": threshold_recall_fpr(labels, scores, .01),
            "recall_at_5pct_fpr": threshold_recall_fpr(labels, scores, .05),
            "auroc": auroc(labels, scores)}


def quantile(values: Sequence[float], q: float) -> float:
    s = sorted(float(x) for x in values)
    if not s:
        return float("nan")
    k = (len(s) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _metric_values(rows: Sequence[dict[str, Any]], indices: Sequence[int], scores: Sequence[float]) -> tuple[list[int], list[float]]:
    return labels_for(rows, indices), [float(scores[i]) for i in indices]


def episode_bootstrap(rows: Sequence[dict[str, Any]], indices: Sequence[int], scores: Sequence[float],
                      repetitions: int, seed: int) -> dict[str, Any]:
    """Percentile episode bootstrap, resampling complete eligible trajectories with replacement."""
    by_episode: dict[str, list[int]] = collections.defaultdict(list)
    for i in indices:
        by_episode[str(rows[i].get("dataset", "")) + ":" + str(rows[i]["episode_id"])].append(i)
    episodes = list(by_episode)
    if not episodes or not repetitions:
        return {}
    rng = random.Random(seed)
    samples: dict[str, list[float]] = {"recall_at_1pct_fpr": [], "recall_at_5pct_fpr": [], "auroc": []}
    for _ in range(repetitions):
        chosen = [rng.choice(episodes) for _ in episodes]
        sampled = [i for episode in chosen for i in by_episode[episode]]
        ys, ss = _metric_values(rows, sampled, scores)
        if not any(ys) or all(ys):
            continue
        m = detection_metrics(ys, ss)
        samples["recall_at_1pct_fpr"].append(m["recall_at_1pct_fpr"]["recall"])
        samples["recall_at_5pct_fpr"].append(m["recall_at_5pct_fpr"]["recall"])
        samples["auroc"].append(m["auroc"])
    return {k: {"low_95": quantile(v, .025), "high_95": quantile(v, .975), "valid_replicates": len(v)}
            for k, v in samples.items()}


def aggregate_seed_metric(per_seed: dict[str, dict[str, Any]], path: str) -> dict[str, Any]:
    vals = []
    for result in per_seed.values():
        obj: Any = result
        for key in path.split("."):
            obj = obj[key]
        vals.append(float(obj))
    return {"mean": statistics.mean(vals), "range": [min(vals), max(vals)]}
