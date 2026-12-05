"""Recompute combined incident-catalogue statistics (01's 22 + 01b's new incidents)
from corpus/records/policy-incident-expansion.jsonl, which carries both:
  - rows 001-022: 01's original 22 incidents (row01=1..22), ERRATA-corrected
    (prevention tag corrected to 20/22 boring/both per ERRATA [069]; PocketOS
    naming and postmark-mcp figures corrected per ERRATA [066]/[070]).
  - rows 023-044: 01b's 22 new incidents.
Outputs frequency table, co-occurrence matrix, top 3-way co-occurrences,
preventability count, and D11-only count, all printed for the report.
"""
import json
from collections import Counter
from itertools import combinations

DIMS = [f"D{i}" for i in range(1, 12)]

records = []
with open("corpus/records/policy-incident-expansion.jsonl") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        records.append(json.loads(line))

n = len(records)
assert n == 43, f"expected 43 records (22+21), got {n}"

def dims_of(r):
    return [t for t in r["topics"] if t in DIMS]

def prev_of(r):
    for t in r["topics"]:
        if t.startswith("prev:"):
            return t.split(":")[1]
    return None

# 1. frequency table
freq = Counter()
for r in records:
    for d in dims_of(r):
        freq[d] += 1

print("=== Dimension frequency (n=%d) ===" % n)
for d, c in sorted(freq.items(), key=lambda kv: -kv[1]):
    print(f"{d}: {c} ({c/n:.0%})")

# 2. pairwise co-occurrence matrix
pair_counts = Counter()
for r in records:
    ds = sorted(set(dims_of(r)))
    for a, b in combinations(ds, 2):
        pair_counts[(a, b)] += 1

print("\n=== Co-occurrence matrix ===")
header = "    " + " ".join(f"{d:>4}" for d in DIMS)
print(header)
for d1 in DIMS:
    row = []
    for d2 in DIMS:
        if d1 == d2:
            row.append(freq[d1])
        else:
            key = tuple(sorted((d1, d2)))
            row.append(pair_counts.get(key, 0))
    print(f"{d1:>4}" + " ".join(f"{v:>4}" for v in row))

# 3. top 3-way co-occurrences
triple_counts = Counter()
for r in records:
    ds = sorted(set(dims_of(r)))
    for combo in combinations(ds, 3):
        triple_counts[combo] += 1

print("\n=== Top 10 three-way co-occurrences ===")
for combo, c in triple_counts.most_common(10):
    print(combo, c)

# 4. preventability
prev_counts = Counter()
for r in records:
    prev_counts[prev_of(r)] += 1
preventable = prev_counts.get("boring", 0) + prev_counts.get("both", 0)
print("\n=== Preventability ===")
print(dict(prev_counts))
print(f"preventable (boring+both): {preventable}/{n} ({preventable/n:.0%})")

# 5. D11-only count (D11 present, and no other dimension co-occurring... but
#    per 01's own framing, "D11-only" means: D11 present AND not reducible to
#    any other single structural dimension alone explaining harm -- here we
#    report the literal count of records whose *only* D-code is D11, and
#    separately the count of records carrying D11 at all.)
d11_all = [r["id"] for r in records if "D11" in dims_of(r)]
d11_only = [r["id"] for r in records if dims_of(r) == ["D11"]]
print("\n=== D11 ===")
print(f"records carrying D11 at all: {len(d11_all)} -> {d11_all}")
print(f"records with D11 as the ONLY code (pure 'rogue AI', no structural co-cause): {len(d11_only)} -> {d11_only}")

# 6. D4-alone (no D2/D5) count, per ERRATA [068] correction check
d4_alone = [r["id"] for r in records if "D4" in dims_of(r) and "D2" not in dims_of(r) and "D5" not in dims_of(r)]
print("\n=== D4 alone (no D2/D5) ===")
print(f"{len(d4_alone)} -> {d4_alone}")
