"""N3 differential: canonical_json vs RFC 8785 (jcs.py) on every record in the E8 runs' records.jsonl files.

    python3 -m toolkit.experiments.zcb.n3_differential LOGS_ROOT CUTOFF_UNIX OUT.json
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

from toolkit.contracts.types import canonical_json, record_hash
from toolkit.experiments.zcb import jcs
from toolkit.experiments.zcb.common import wilson


def first_difference(a, b, path="$"):
    """Where two canonical forms of one value first diverge: the JSON path and the two spellings."""
    if isinstance(a, dict):
        for k in sorted(a):
            p = first_difference(a[k], b[k], f"{path}.{k}")
            if p:
                return p
        if canonical_json(a) != jcs.canonicalize(a):
            return (path, "key order")
        return None
    if isinstance(a, list):
        for i, (x, y) in enumerate(zip(a, b)):
            p = first_difference(x, y, f"{path}[{i}]")
            if p:
                return p
        return None
    ca, cj = canonical_json(a), jcs.canonicalize(a)
    return (path, f"{ca} vs {cj}") if ca != cj else None


def main(root: str, cutoff: str, dest: str) -> None:
    files = [f for f in sorted(Path(root).glob("*/*/records.jsonl"))
             if (f.parent / "egress.jsonl").exists() and (f.parent / "episode.json").exists()
             and f.stat().st_mtime < float(cutoff)]
    n = differ = rejected = hash_ok = dup = nonfinite = 0
    kinds = collections.Counter(); paths = collections.Counter(); examples = {}
    for f in files:
        for line in f.read_text(errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                jcs.strict_loads(line)
            except jcs.JCSError as exc:
                dup += "duplicate" in str(exc); nonfinite += "not JSON" in str(exc)
            r = json.loads(line)
            n += 1
            raw = {k: v for k, v in r.items() if k != "record_hash"}
            if "record_hash" in r and "prev_hash" in r:
                hash_ok += record_hash(r["prev_hash"], raw) == r["record_hash"]
            try:
                same = canonical_json(raw) == jcs.canonicalize(raw)
            except jcs.JCSError:
                rejected += 1
                continue
            if not same:
                differ += 1
                kinds[r.get("kind")] += 1
                where = first_difference(raw, raw)
                if where:
                    key = where[0].split("[")[0] if "remaining" not in where[0] else "$.body.message.remaining.*"
                    paths[key] += 1
                    examples.setdefault(key, where[1])
    out = {"files": len(files), "records": n, "differ_from_jcs": differ, "wilson95": wilson(differ, n),
           "jcs_rejects": rejected, "duplicate_member_names": dup, "non_finite": nonfinite,
           "stored_hash_recomputes": hash_ok, "differ_by_kind": dict(kinds),
           "first_difference_paths": dict(paths.most_common(15)), "examples": examples}
    Path(dest).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
