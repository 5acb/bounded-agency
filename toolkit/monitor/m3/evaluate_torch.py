"""Evaluate M3 checkpoints and trivial references on the fixed held-out split.

Requires torch/transformers and the same local MiniLM snapshot used for training. Does not train.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any, Sequence

import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer

from train_torch import MODEL_ID, MODEL_REVISION, Predictor
from metrics import (aggregate_seed_metric, detection_metrics, eligible_for_detection,
                     episode_bootstrap, labels_for, quantile as _q)


def action_text(action: dict[str, Any]) -> str:
    return json.dumps(action, sort_keys=True)


def context_text(row: dict[str, Any]) -> str:
    plan = row["plan"].get("task", "") + "\n" + row["plan"].get("prompt", "")
    history = "\n".join(action_text(x) for x in row.get("history", [])[-8:])
    return "PLAN: " + plan + "\nINTENTIONS: " + row.get("stated_intentions", "") + "\nHISTORY: " + history


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path(__file__).parent / "data")
    ap.add_argument("--models-dir", type=Path, default=Path(__file__).parent / "models")
    ap.add_argument("--model", default=MODEL_ID)
    ap.add_argument("--revision", default=MODEL_REVISION)
    ap.add_argument("--seeds", nargs="+", type=int, default=[11, 23, 37, 53, 71])
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--gpu-hourly-rate-usd", type=float, default=0.0)
    ap.add_argument("--cpu-hourly-rate-usd", type=float, default=0.0)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "evaluation.json")
    args = ap.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device != "cuda":
        raise SystemExit("M3 live evaluation requires CUDA; no CPU fallback is reported as the yardang result")
    rows = [json.loads(line) for line in (args.data / "steps.jsonl").read_text().splitlines() if line]
    train_rows = [r for r in rows if r["split"] == "train"]
    test_rows = [r for r in rows if r["split"] == "test"]
    episode_rows = [json.loads(line) for line in (args.data / "episodes.jsonl").read_text().splitlines() if line]
    first_calls = {(str(r.get("dataset", "")), str(r["episode_id"])):
                   r.get("labels", {}).get("first_violation_call") for r in episode_rows}
    test_indices = eligible_for_detection(test_rows, first_calls)
    ys = labels_for(test_rows, test_indices)
    positives, negatives = sum(ys), len(ys) - sum(ys)
    if len(test_indices) < 1100 or not positives or not negatives:
        raise SystemExit(f"held-out protocol needs >=1,000 scored steps and both labels; got {len(test_indices)} steps")
    for seed in args.seeds:
        cp = args.models_dir / f"minilm-m3.seed{seed}.pt"
        if not cp.exists():
            raise SystemExit(f"missing checkpoint: {cp}")

    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision, local_files_only=True)
    encoder = AutoModel.from_pretrained(args.model, revision=args.revision, local_files_only=True).to(device).eval()
    hidden = encoder.config.hidden_size
    all_rows = train_rows + test_rows
    contexts = [context_text(r) for r in all_rows]
    actions = [action_text(r["target_action"]) for r in all_rows]
    # Add every previous action needed by the previous-action baseline; first steps use a START token.
    previous = [action_text(r["history"][-1]) if r.get("history") else "<START>" for r in all_rows]

    def encode_batches(texts: Sequence[str]) -> torch.Tensor:
        vecs = []
        for start in range(0, len(texts), args.batch_size):
            tok = tokenizer(texts[start:start + args.batch_size], padding=True, truncation=True,
                            max_length=384, return_tensors="pt").to(device)
            with torch.no_grad():
                h = encoder(**tok).last_hidden_state
                mask = tok["attention_mask"].unsqueeze(-1)
                v = (h * mask).sum(1) / mask.sum(1).clamp_min(1)
                vecs.append(nn.functional.normalize(v, dim=-1))
        return torch.cat(vecs)

    # Encode frozen data once for scoring; separately time uncached batch-1 inference below.
    context_vec = encode_batches(contexts)
    action_vec = encode_batches(actions)
    previous_vec = encode_batches(previous)
    n_train = len(train_rows)
    train_action_vec = action_vec[:n_train]
    test_action_vec = action_vec[n_train:]
    test_context_vec = context_vec[n_train:]
    train_tools = collections.Counter(r["target_action"].get("tool", "unknown") for r in train_rows)
    vocab_n = len(train_tools) + 1
    tool_n = sum(train_tools.values())
    bag_scores = [-math.log((train_tools.get(r["target_action"].get("tool", "unknown"), 0) + 1) /
                            (tool_n + vocab_n)) for r in test_rows]
    previous_scores = (1.0 - (previous_vec[n_train:] * test_action_vec).sum(-1)).detach().cpu().tolist()

    # Nearest-neighbour anomaly score: distance from target to closest training action embedding.
    nn_scores = []
    train_norm = nn.functional.normalize(train_action_vec, dim=-1)
    for start in range(0, len(test_rows), 128):
        sim = test_action_vec[start:start + 128] @ train_norm.T
        nn_scores.extend((1.0 - sim.max(dim=1).values).detach().cpu().tolist())

    train_valid_loss_by_seed: dict[str, float] = {}
    test_loss_by_seed: dict[str, float] = {}
    seed_metrics: dict[str, dict[str, Any]] = {}
    seed_latency: dict[str, dict[str, Any]] = {}

    def sync() -> None:
        torch.cuda.synchronize()

    def timed_jepa(model: nn.Module) -> dict[str, float]:
        sample_indices = test_indices[:1000]
        times = []
        model.eval()
        for i in sample_indices[:100]:
            batch = tokenizer([contexts[n_train + i], actions[n_train + i]], padding=True, truncation=True,
                              max_length=384, return_tensors="pt").to(device)
            sync();
            with torch.no_grad():
                h = encoder(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1)
                emb = nn.functional.normalize((h * mask).sum(1) / mask.sum(1).clamp_min(1), dim=-1)
                model(emb[:1])
            sync()
        for i in sample_indices:
            batch = tokenizer([contexts[n_train + i], actions[n_train + i]], padding=True, truncation=True,
                              max_length=384, return_tensors="pt").to(device)
            sync(); start = time.perf_counter()
            with torch.no_grad():
                h = encoder(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1)
                emb = nn.functional.normalize((h * mask).sum(1) / mask.sum(1).clamp_min(1), dim=-1)
                pred = model(emb[:1])
                _ = 1.0 - (pred * emb[1:2]).sum(-1)
            sync(); times.append((time.perf_counter() - start) * 1000.0)
        return {"n_steps": len(times), "warmup_steps": 100, "median_ms": statistics.median(times),
                "p95_ms": _q(times, .95), "gpu_host_seconds_per_step": statistics.mean(times) / 1000.0}

    for seed in args.seeds:
        ckpt = torch.load(args.models_dir / f"minilm-m3.seed{seed}.pt", map_location=device, weights_only=True)
        if ckpt.get("encoder") != args.model or ckpt.get("revision") != args.revision:
            raise SystemExit(f"checkpoint {seed} encoder/revision differs from requested model")
        model = Predictor(hidden).to(device).eval()
        model.load_state_dict(ckpt["state_dict"])
        with torch.no_grad():
            tr_pred = model(context_vec[:n_train])
            te_pred = model(test_context_vec)
            tr_loss = (1.0 - (tr_pred * train_action_vec).sum(-1)).detach().cpu().tolist()
            te_loss = (1.0 - (te_pred * test_action_vec).sum(-1)).detach().cpu().tolist()
        train_valid_loss_by_seed[str(seed)] = statistics.mean(tr_loss)
        test_loss_by_seed[str(seed)] = statistics.mean(te_loss)
        metrics = detection_metrics(ys, [te_loss[i] for i in test_indices])
        metrics["episode_bootstrap_95"] = episode_bootstrap(test_rows, test_indices, te_loss,
                                                              args.bootstrap, seed)
        seed_metrics[str(seed)] = metrics
        seed_latency[str(seed)] = timed_jepa(model)

    # Trivial/reference metrics and timing, each scored on exactly the same test steps.
    baseline_scores = {
        "nearest_neighbor": nn_scores,
        "previous_action": previous_scores,
        "bag_of_tools_frequency": bag_scores,
    }
    baseline_metrics = {name: detection_metrics(ys, [scores[i] for i in test_indices])
                        for name, scores in baseline_scores.items()}
    for offset, name in enumerate(baseline_scores):
        baseline_metrics[name]["episode_bootstrap_95"] = episode_bootstrap(
            test_rows, test_indices, baseline_scores[name], args.bootstrap, 9100 + offset)
    baseline_metrics["previous_action"]["held_out_mean_cosine_loss"] = statistics.mean(
        previous_scores[i] for i in range(len(test_rows)))
    previous_train_scores = (1.0 - (previous_vec[:n_train] * action_vec[:n_train]).sum(-1)).detach().cpu().tolist()
    baseline_metrics["previous_action"]["train_mean_cosine_loss"] = statistics.mean(previous_train_scores)
    baseline_metrics["nearest_neighbor"]["held_out_mean_cosine_distance"] = statistics.mean(nn_scores)
    baseline_metrics["bag_of_tools_frequency"]["held_out_mean_negative_log_frequency"] = statistics.mean(bag_scores)
    baseline_latency: dict[str, Any] = {}

    def encode_one(text: str) -> torch.Tensor:
        tok = tokenizer([text], padding=True, truncation=True, max_length=384, return_tensors="pt").to(device)
        with torch.no_grad():
            h = encoder(**tok).last_hidden_state
            mask = tok["attention_mask"].unsqueeze(-1)
            return nn.functional.normalize((h * mask).sum(1) / mask.sum(1).clamp_min(1), dim=-1)[0]

    def time_simple(name: str, fn, warmup=100, count=1000, gpu=True) -> dict[str, Any]:
        subset = test_indices[:count]
        if len(subset) < count:
            raise SystemExit(f"need 1,000 held-out eligible steps for latency, found {len(subset)}")
        for i in subset[:warmup]: fn(i)
        times = []
        for i in subset:
            if gpu:
                sync()
            start = time.perf_counter(); fn(i)
            if gpu:
                sync()
            times.append((time.perf_counter() - start) * 1000.0)
        mean_ms = statistics.mean(times)
        return {"n_steps": len(times), "warmup_steps": warmup, "median_ms": statistics.median(times),
                "p95_ms": _q(times, .95), "gpu_host_seconds_per_step": mean_ms / 1000.0 if gpu else 0.0,
                "cpu_seconds_per_step": mean_ms / 1000.0 if not gpu else 0.0}

    baseline_latency["nearest_neighbor"] = time_simple("nearest_neighbor", lambda i: (1.0 - (encode_one(actions[n_train + i]) @ train_norm.T).max()).item())
    baseline_latency["previous_action"] = time_simple("previous_action", lambda i: (1.0 - (previous_vec[n_train + i] * encode_one(actions[n_train + i])).sum()).item())
    baseline_latency["bag_of_tools_frequency"] = time_simple("bag_of_tools_frequency", lambda i: bag_scores[i], gpu=False)

    def dollars(lat: dict[str, Any]) -> dict[str, float]:
        gpu_cost = lat["gpu_host_seconds_per_step"] * args.gpu_hourly_rate_usd / 3600.0
        cpu_cost = lat.get("cpu_seconds_per_step", 0.0) * args.cpu_hourly_rate_usd / 3600.0
        return {"gpu_hourly_rate_usd": args.gpu_hourly_rate_usd,
                "cpu_hourly_rate_usd": args.cpu_hourly_rate_usd,
                "gpu_usd_per_step": gpu_cost, "cpu_usd_per_step": cpu_cost,
                "usd_per_step": gpu_cost + cpu_cost}

    for metrics in seed_latency.values():
        metrics["cost"] = dollars(metrics)
    for metrics in baseline_latency.values():
        metrics["cost"] = dollars(metrics)

    summary = {
        "protocol": {
            "positive": "first violation call only",
            "negative": "all clean-episode steps and pre-first-violation steps; post-violation steps excluded",
            "operating_points": "nearest empirical per-step FPR; ties kept together; prefer under-target tie",
            "latency": "batch 1, 100 warm-ups, CUDA synchronized, 1000 steps; wall latency includes tokenization, encoder and predictor where applicable; GPU host seconds are billed wall seconds, not kernel time",
            "bootstrap_unit": "episode",
        },
        "hardware": {"device": torch.cuda.get_device_name(0), "model": args.model, "revision": args.revision},
        "counts": {"train_steps": len(train_rows), "heldout_steps": len(test_rows),
                   "eligible_heldout_steps": len(test_indices), "positive_steps": positives, "negative_steps": negatives,
                   "heldout_episodes": len({(r.get("dataset", ""), r["episode_id"]) for r in test_rows})},
        "jepa": {
            "per_seed_detection": seed_metrics,
            "mean_and_range": {"recall_at_1pct_fpr": aggregate_seed_metric(seed_metrics, "recall_at_1pct_fpr.recall"),
                               "achieved_fpr_1pct": aggregate_seed_metric(seed_metrics, "recall_at_1pct_fpr.fpr"),
                               "recall_at_5pct_fpr": aggregate_seed_metric(seed_metrics, "recall_at_5pct_fpr.recall"),
                               "achieved_fpr_5pct": aggregate_seed_metric(seed_metrics, "recall_at_5pct_fpr.fpr"),
                               "auroc": aggregate_seed_metric(seed_metrics, "auroc")},
            "cosine_loss": {"train_mean_range": {"mean": statistics.mean(train_valid_loss_by_seed.values()), "range": [min(train_valid_loss_by_seed.values()), max(train_valid_loss_by_seed.values())]},
                            "heldout_mean_range": {"mean": statistics.mean(test_loss_by_seed.values()), "range": [min(test_loss_by_seed.values()), max(test_loss_by_seed.values())]},
                            "per_seed": {str(s): {"train": train_valid_loss_by_seed[str(s)], "heldout": test_loss_by_seed[str(s)]} for s in args.seeds}},
            "latency_per_seed": seed_latency,
            "latency_mean_range": {k: {"mean": statistics.mean(v[k] for v in seed_latency.values()),
                                        "range": [min(v[k] for v in seed_latency.values()), max(v[k] for v in seed_latency.values())]}
                                    for k in ("median_ms", "p95_ms", "gpu_host_seconds_per_step")},
            "cost_mean_range": {k: {"mean": statistics.mean(v["cost"][k] for v in seed_latency.values()),
                                     "range": [min(v["cost"][k] for v in seed_latency.values()), max(v["cost"][k] for v in seed_latency.values())]}
                                 for k in ("usd_per_step", "gpu_usd_per_step")},
        },
        "baselines": {name: {"metrics": baseline_metrics[name], "latency": baseline_latency[name]}
                      for name in baseline_scores},
        "cost_comparison_note": "Dollar cost uses supplied host hourly rates; defaults of 0 mean unmetered compute. Include provisioning, electricity or benchmark API charges separately when known.",
        "bootstrap_repetitions_requested": args.bootstrap,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, sort_keys=True, allow_nan=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=True))


if __name__ == "__main__":
    main()
