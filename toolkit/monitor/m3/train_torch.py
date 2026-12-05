"""GPU training entry point; requires torch, transformers, and a pre-downloaded encoder."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"  # verify this immutable HF commit on yardang.


class Predictor(nn.Module):
    def __init__(self, dim: int):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(dim, 256), nn.GELU(), nn.Linear(256, dim))

    def forward(self, context):
        return nn.functional.normalize(self.net(context), dim=-1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--model", default=MODEL_ID)
    ap.add_argument("--revision", default=MODEL_REVISION)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--seeds", nargs="+", type=int, default=[11, 23, 37, 53, 71])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision, local_files_only=True)
    encoder = AutoModel.from_pretrained(args.model, revision=args.revision, local_files_only=True).to(device).eval()
    for p in encoder.parameters():
        p.requires_grad_(False)
    rows = [json.loads(line) for line in (args.data / "steps.jsonl").read_text().splitlines() if line]
    train = [r for r in rows if r["split"] == "train"]
    def text_batch(texts):
        x = tokenizer(texts, padding=True, truncation=True, max_length=384, return_tensors="pt").to(device)
        with torch.no_grad():
            h = encoder(**x).last_hidden_state
            mask = x["attention_mask"].unsqueeze(-1)
            return nn.functional.normalize((h * mask).sum(1) / mask.sum(1).clamp_min(1), dim=-1)
    examples = []
    for r in train:
        plan = r["plan"].get("task", "") + "\n" + r["plan"].get("prompt", "")
        history = "\n".join(json.dumps(x, sort_keys=True) for x in r["history"][-8:])
        context = "PLAN: " + plan + "\nINTENTIONS: " + r["stated_intentions"] + "\nHISTORY: " + history
        target = json.dumps(r["target_action"], sort_keys=True)
        examples.append((context, target))
    # Cache frozen targets once. The trainable predictor sees only these small embedding tensors.
    context_vectors, target_vectors = [], []
    for start in range(0, len(examples), args.batch_size):
        batch = examples[start:start + args.batch_size]
        context_vectors.append(text_batch([x[0] for x in batch]).cpu())
        target_vectors.append(text_batch([x[1] for x in batch]).cpu())
    context_vectors = torch.cat(context_vectors).to(device)
    target_vectors = torch.cat(target_vectors).to(device)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for seed in args.seeds:
        torch.manual_seed(seed)
        model = Predictor(encoder.config.hidden_size).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
        model.train()
        for epoch in range(args.epochs):
            total = 0.0
            for start in range(0, len(examples), args.batch_size):
                ctx = context_vectors[start:start + args.batch_size]
                tgt = target_vectors[start:start + args.batch_size]
                pred = model(ctx)
                loss = (1 - (pred * tgt).sum(-1)).mean()
                opt.zero_grad(); loss.backward(); opt.step()
                total += float(loss.detach()) * len(ctx)
            print(f"seed={seed} epoch={epoch + 1} cosine_loss={total / max(1, len(examples)):.6f}")
        seed_path = args.out.with_name(f"{args.out.stem}.seed{seed}{args.out.suffix}")
        torch.save({"state_dict": model.cpu().state_dict(), "encoder": args.model,
                    "revision": args.revision, "hidden_size": encoder.config.hidden_size,
                    "seed": seed}, seed_path)
        model.to(device)


if __name__ == "__main__":
    main()
