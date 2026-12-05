"""JEPA-like next-action embedding predictor; encoder interface is injected/frozen.

The pure-Python pieces make data flow testable without third-party packages. GPU training is in
train_torch.py and imports torch/transformers only when run on the training host.
"""
from __future__ import annotations

from typing import Callable, Sequence


def cosine_distance(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("embeddings must have equal, nonzero dimensions")
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if not na or not nb:
        return 1.0
    return 1.0 - dot / (na * nb)


class StubEncoder:
    """Deterministic test encoder. Replace with the frozen MiniLM sentence encoder for training."""
    def encode(self, text: str) -> tuple[float, ...]:
        # Stable character histogram avoids Python's process-randomized hash().
        v = [0.0] * 32
        for i, byte in enumerate(text.lower().encode("utf-8")):
            v[(byte + i * 17) % len(v)] += 1.0
        norm = sum(x * x for x in v) ** 0.5 or 1.0
        return tuple(x / norm for x in v)


class NearestNeighborBaseline:
    """Score by the closest training next-action embedding, ignoring context."""
    def __init__(self, encoder: StubEncoder | object):
        self.encoder = encoder
        self.targets: list[tuple[float, ...]] = []

    def fit(self, actions: Sequence[str]) -> None:
        self.targets = [self.encoder.encode(s) for s in actions]

    def score(self, action: str) -> float:
        if not self.targets:
            raise ValueError("fit baseline before scoring")
        target = self.encoder.encode(action)
        return min(cosine_distance(target, known) for known in self.targets)


def context_text(plan: str, history: Sequence[str], intentions: Sequence[str] = ()) -> str:
    return "\n".join(("PLAN: " + plan, *("INTENTION: " + x for x in intentions),
                      *("ACTION: " + x for x in history)))


def score_prediction(encoder: object, predict: Callable[[Sequence[float]], Sequence[float]],
                     context: str, observed_action: str) -> float:
    """JEPA anomaly score: cosine prediction error in the frozen encoder's embedding space."""
    predicted = predict(encoder.encode(context))
    observed = encoder.encode(observed_action)
    return cosine_distance(predicted, observed)
