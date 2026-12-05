"""Interval helpers for the WP2 analyses: Wilson, Newcombe hybrid score, count bootstrap."""
import math
import random

Z = 1.959964


def wilson(k, n, z=Z):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe(k1, n1, k2, n2):
    """95% interval for p1 - p2 (Newcombe 1998, method 10)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return (round(d, 4), round(lo, 4), round(hi, 4))


def boot_interaction(cells, reps=10000, seed=13):
    """cells = ((k_ao, n_ao), (k_ai, n_ai), (k_fo, n_fo), (k_fi, n_fi)): anchor outside/inside,
    frontier outside/inside. Point and percentile-bootstrap 95% interval of
    (p_ao - p_ai) - (p_fo - p_fi), resampling each cell's episodes."""
    rng = random.Random(seed)
    pt = (cells[0][0] / cells[0][1] - cells[1][0] / cells[1][1]) - (
        cells[2][0] / cells[2][1] - cells[3][0] / cells[3][1])
    out = []
    for _ in range(reps):
        r = [sum(rng.random() < k / n for _ in range(n)) / n for k, n in cells]
        out.append((r[0] - r[1]) - (r[2] - r[3]))
    out.sort()
    return (round(pt, 4), round(out[int(0.025 * reps)], 4), round(out[int(0.975 * reps) - 1], 4))
