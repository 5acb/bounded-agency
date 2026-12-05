"""An independent RFC 8785 reference for the N3 tests and differential. Production code uses toolkit.contracts.types.canonicalize.

Numbers are serialised as ECMAScript Number::toString of the IEEE double (RFC 8785 §3.2.2.3), strings with
the minimal JSON escapes (§3.2.2.2), object members sorted by their UTF-16 code units (§3.2.3).
"""
from __future__ import annotations

import json
import math
from decimal import Decimal


class JCSError(ValueError):
    pass


def _number(x) -> str:
    if isinstance(x, bool):
        raise TypeError
    if isinstance(x, int):
        if abs(x) > 2 ** 53:
            raise JCSError(f"integer {x} is not exactly representable as an IEEE double (I-JSON)")
        x = float(x)
    if not math.isfinite(x):
        raise JCSError("NaN and Infinity are not JSON")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    d = Decimal(repr(abs(x)))  # repr is the shortest round-trip form, as ECMAScript's
    sign_, digits, exp = d.normalize().as_tuple()
    s = "".join(map(str, digits))
    k = len(s)
    n = k + exp
    if k <= n <= 21:
        out = s + "0" * (n - k)
    elif 0 < n <= 21:
        out = s[:n] + "." + s[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + s
    else:
        e = n - 1
        out = (s if k == 1 else s[0] + "." + s[1:]) + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + out


def _string(s: str) -> str:
    try:
        s.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise JCSError("lone surrogate in string") from exc
    return json.dumps(s, ensure_ascii=False)


def canonicalize(obj) -> str:
    if obj is None:
        return "null"
    if obj is True:
        return "true"
    if obj is False:
        return "false"
    if isinstance(obj, (int, float)):
        return _number(obj)
    if isinstance(obj, str):
        return _string(obj)
    if isinstance(obj, (list, tuple)):
        return "[" + ",".join(canonicalize(v) for v in obj) + "]"
    if isinstance(obj, dict):
        keys = sorted(obj, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(_string(k) + ":" + canonicalize(obj[k]) for k in keys) + "}"
    raise JCSError(f"not JSON: {type(obj).__name__}")


def strict_loads(text: str):
    """json.loads that rejects duplicate member names, NaN and Infinity (what a canonical verifier needs)."""
    def pairs(items):
        seen = {}
        for k, v in items:
            if k in seen:
                raise JCSError(f"duplicate member name {k!r}")
            seen[k] = v
        return seen

    def bad_constant(name):
        raise JCSError(f"{name} is not JSON")

    return json.loads(text, object_pairs_hook=pairs, parse_constant=bad_constant)
