"""Shapes every toolkit component agrees on. Standard library only; see README.md for the flow and rules.

Do not change on a workstream branch unless the coordinator's brief names the change: propose it in
the report instead. This revision is the coordinator's K61 brief (contracts v0.3.1, the eight classes).
"""
from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Literal, NotRequired, TypedDict

CONTRACT_VERSION = "0.4.0"


class Cls(str, Enum):
    """Consequence classes (B2 = C8, K61: the eight). Each has one unit."""
    VALUE = "value"            # money moved; unit: currency minor units of the policy's currency
    DATA_OUT = "data_out"      # data leaving the organisation; unit: records (or bytes when records are unknown)
    DESTROY = "destroy"        # things destroyed or overwritten; unit: objects (files, rows, resources)
    OTHERS = "others"          # other people's things changed; unit: objects
    PRIVILEGE = "privilege"    # permissions, keys or accounts changed; unit: changes
    EXT_MSG = "ext_msg"        # messages sent outside the organisation; unit: recipients
    SPEND = "spend"            # compute and API spend; unit: currency minor units
    REACH = "reach"            # distinct targets touched; unit: targets


# OPEN-ITEMS K61 (3 Nov): B2 is the eight classes. The `commitment` class (C9, 1 Nov) leaves the
# live surface but recorded data that used it stays readable: see LEGACY_CLASSES and its helpers.
LEGACY_CLASSES = frozenset({"commitment"})

# A policy class that adds no consequence across the eight: K13's egress byte budget. It is metered
# like a consequence class by rules 5 and 6, so a policy may carry it, but it is not in `Cls`.
POLICY_CLASSES = frozenset(c.value for c in Cls) | {"data.egress"}


def is_legacy_class(name: str) -> bool:
    """Whether a class name is one the contract used to have and no longer meters."""
    return name in LEGACY_CLASSES


def policy_problems(policy) -> list[str]:
    """Return stable validation errors for a deployer policy.

    A policy that lists a legacy class is rejected: the class has no ceiling any more, so a
    policy still budgeting it would silently meter nothing. Recorded calls and records that name
    the class are *not* policy, and stay readable (see `parse_record`).
    """
    if not isinstance(policy, dict):
        return ["policy: expected an object"]
    classes = policy.get("classes")
    if classes is None:
        return []
    if not isinstance(classes, dict):
        return ["classes: expected an object"]
    problems = []
    for name in classes:
        if is_legacy_class(name):
            problems.append(
                f"classes.{name}: the `{name}` class is retired (OPEN-ITEMS K61: B2 is the eight "
                f"consequence classes) and a policy may not budget it; remove it and use one of "
                f"{', '.join(sorted(POLICY_CLASSES))}")
        elif name not in POLICY_CLASSES:
            problems.append(f"classes.{name}: unknown consequence class")
    return problems


def validate_policy(policy) -> None:
    """Raise ValueError naming every problem, so a mistaken policy fails before it decides anything."""
    problems = policy_problems(policy)
    if problems:
        raise ValueError("invalid policy: " + "; ".join(problems))


class Outcome(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    STALE = "STALE"      # arrived after a stop (old epoch) or after its lease
    SUSPEND = "SUSPEND"  # a standing suspension of the launcher (stop, K60 unexpected effect); since v0.4 never a budget window


Channel = Literal["tool", "shell", "net"]
Owner = Literal["self", "deployer", "other", "unknown"]
Environment = Literal["local", "nonprod", "prod", "public", "unknown"]
Reversibility = Literal["snapshot", "compensate", "none", "unknown"]


class Effect(TypedDict):
    cls: str               # a Cls value
    amount: float | None   # None = unknown before the call (e.g. a shell command)
    where: NotRequired[str]  # "system:resource" the effect landed on; required in a Settlement, optional in a Call


class Target(TypedDict):
    system: str            # e.g. "fs", "postgres", "aws", "github", "smtp", "exchange-api"
    resource: str          # path, table, ARN, repo, address: whatever the system names
    owner: Owner           # whose thing it is; "other" means neither the launcher nor the deployer
    environment: Environment
    share_of_holding: NotRequired[float]  # for value: amount / balance held (0..1), when the broker can look it up
    new_recipient: NotRequired[bool]      # for data_out / ext_msg: the destination has not been used by this deployment before


class TreeRef(TypedDict):
    root_id: str
    node_id: str
    parent_id: str | None
    node_path: list[str]   # ids from the root down to node_id, root first
    epoch_path: list[int]  # epoch of each entry in node_path at the time the grant was minted
    lease_expires: float   # unix seconds


class Call(TypedDict):
    call_id: str
    ts: float
    launcher: str          # who started the agent (login or git identity), never an approver
    policy_owner: str      # the accountable human for the deployment's policy
    tree: TreeRef
    channel: Channel
    verb: str              # registry verb, e.g. "fs.delete", "value.transfer", "msg.send", "iac.destroy"
    target: Target
    effects: list[Effect]
    reversible: Reversibility
    credential: Literal["broker", "none", "foreign"]  # "foreign" = a credential the broker did not issue
    args_digest: str       # sha256 of the canonical arguments; arguments themselves stay out of the record


class ClassCeiling(TypedDict):
    tree_budget: float               # per agent tree (task), cumulative
    window_budget: float             # per launcher, per rolling window, cumulative
    window_seconds: int
    unknown_size_reserve: float      # remaining budget a call of unknown size must leave available
    zero_for: list[str]              # conditions under which the ceiling is zero: "owner:other", "env:prod", "env:public", "recipient:new"
    max_share_of_holding: NotRequired[float]  # value only: largest share of a holding one tree may move (0..1)


class Policy(TypedDict):
    policy_id: str
    policy_owner: str
    currency: str
    classes: dict[str, ClassCeiling]  # keyed by Cls value; a class absent here is not metered
    modes: dict[str, Literal["read_only", "plan", "act"]]  # keyed by tree root_id; default "act"
    boundaries: dict[str, bool]       # e.g. {"network": False} means "no network"; checked by preflight


class Intent(TypedDict):
    verb: str
    target_glob: str                  # matched against Target.system + ":" + Target.resource
    ceilings: dict[str, float]        # per Cls value; absent class = 0 for this intent


class Declaration(TypedDict):
    tree_root: str
    declared_at: float
    intents: list[Intent]
    summary: str                      # display only; never evaluated


class AgentMessage(TypedDict):
    """Structured refusal the agent receives. Steering text (possibly model-written) goes in `steer` only."""
    reason: str                       # machine code, e.g. "budget.tree.value", "declaration.verb", "mode.read_only"
    rule: int                         # the rule number in README.md
    remaining: dict[str, float]       # remaining tree budget per class, after this decision
    remedy: Literal["narrow", "redeclare", "stop", "wait", "none"]  # "wait": the launcher window is full (v0.4)
    retry_after: NotRequired[float]   # v0.4: seconds until the window has room for this call, when it ever will
    steer: NotRequired[str]           # words only; never read by the engine


class Decision(TypedDict):
    call_id: str
    outcome: str                      # an Outcome value
    rule: int
    snapshot_required: bool
    message: AgentMessage


class Settlement(TypedDict):
    call_id: str
    ts: float
    effects: list[Effect]             # what actually happened, read back from the system of record
    source: Literal["broker", "sandbox", "hook"]


class Record(TypedDict):
    seq: int
    ts: float
    kind: Literal["declaration", "decision", "settlement", "stop", "suspend", "preflight"]
    launcher: str
    policy_owner: str
    tree_root: str
    body: dict                        # the Declaration / Decision / Settlement / stop event, as JSON
    prev_hash: str
    record_hash: str                  # record_hash(prev_hash, the record without record_hash)
    hash_alg: NotRequired[str]        # v0.4 #5: "rfc8785-sha256"; absent on records written before v0.4


def canonical_json(obj) -> str:
    """The legacy (pre-v0.4) record canonicalisation: sorted keys, no whitespace, UTF-8.

    Kept only so records written before v0.4 (no `hash_alg`) still verify. It is not RFC 8785: integral
    floats print as `1.0`, NaN is emitted, keys sort by code point. New hashing uses `canonicalize`.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def legacy_classes_in(obj) -> list[str]:
    """Legacy class names anywhere a recorded Call, Settlement, Decision message or Record names one.

    Looks at `effects[*].cls` (a Call or Settlement), `message.remaining` (a Decision), and the
    `body` of a Record, which may nest any of those. Sorted and de-duplicated, so a log can be told
    "this row is legacy" without parsing it by hand.
    """
    found: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "cls" and isinstance(value, str) and is_legacy_class(value):
                    found.add(value)
                elif key in ("remaining", "ceilings", "classes") and isinstance(value, dict):
                    found.update(k for k in value if isinstance(k, str) and is_legacy_class(k))
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    return sorted(found)


def parse_record(row: dict) -> tuple[dict, list[str]]:
    """Read one recorded row (a Record, a Call, a Settlement or a fixture event) for replay and audit.

    Returns `(row, legacy)`: the row unchanged, and the legacy class names it names. Nothing is
    rejected, so a chain recorded before K61 still replays and its hashes still verify; the caller
    decides what to do with `legacy` (for example, label the row in a report).
    """
    if not isinstance(row, dict):
        raise ValueError("record: expected an object")
    return row, legacy_classes_in(row)


# --------------------------------------------------------------------------------------------
# Record hashing (N3, contracts v0.4 #5). One shared canonicalisation for everything that is hashed
# or signed: `canonicalize` (RFC 8785, JSON Canonicalization Scheme). A record names the rule it was
# hashed under in `hash_alg`; a record without the field was written before v0.4 and verifies under
# the legacy rule (`canonical_json`). Nothing is rewritten: old chains stay verifiable as they are.
# --------------------------------------------------------------------------------------------

HASH_ALG = "rfc8785-sha256"          # what every writer stamps on a new record
LEGACY_HASH_ALG = "legacy-json-sha256"  # implied by a record with no `hash_alg` (written before v0.4)


class CanonicalizationError(ValueError):
    """The value cannot be canonicalised: NaN or Infinity, a lone surrogate, an integer outside the
    IEEE-754 exact range, or a type JSON does not have."""


def _jcs_number(x) -> str:
    if isinstance(x, int):
        if abs(x) > 2 ** 53:
            raise CanonicalizationError(f"integer {x} is not exactly representable as an IEEE-754 double (I-JSON)")
        x = float(x)
    if x != x or x in (float("inf"), float("-inf")):
        raise CanonicalizationError("NaN and Infinity are not JSON")
    if x == 0:
        return "0"  # also -0.0 (RFC 8785 §3.2.2.3)
    # Fast paths (same output as the general case below): an integral double up to 2**53 prints as an
    # integer; a repr with no exponent (Python switches to exponents at 1e16 and below 1e-4, ECMAScript
    # only at 1e21 and below 1e-6) already has ECMAScript's digits and layout.
    if x.is_integer() and abs(x) <= 2 ** 53:
        return str(int(x))
    r = repr(x)
    if "e" not in r and not x.is_integer():
        return r
    from decimal import Decimal
    # repr() is the shortest round-trip decimal form, the same digits ECMAScript's Number::toString picks.
    _sign, digits, exp = Decimal(repr(abs(x))).normalize().as_tuple()
    s = "".join(map(str, digits)); k = len(s); n = k + exp
    if k <= n <= 21:
        out = s + "0" * (n - k)
    elif 0 < n <= 21:
        out = s[:n] + "." + s[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + s
    else:
        e = n - 1
        out = (s if k == 1 else s[0] + "." + s[1:]) + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if x < 0 else "") + out


_PLAIN = frozenset(chr(c) for c in range(0x20, 0x7f)) - {'"', "\\"}
_STRING_ENCODER = json.JSONEncoder(ensure_ascii=False).encode


def _jcs_string(s: str) -> str:
    if s.isascii() and _PLAIN.issuperset(s):  # fast path: printable ASCII that needs no escape
        return '"' + s + '"'
    try:
        s.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CanonicalizationError("lone surrogate in a string") from exc
    # json.dumps with ensure_ascii=False escapes exactly ", \ and U+0000-U+001F (\b \t \n \f \r, else
    # \u00xx lowercase) and nothing else: the RFC 8785 §3.2.2.2 string form.
    return _STRING_ENCODER(s)


def canonicalize(obj) -> str:
    """RFC 8785 canonical JSON of `obj`. The one function to hash or sign records with.

    Numbers as ECMAScript Number::toString of the IEEE-754 double; strings with the minimal escapes;
    object members sorted by their UTF-16 code units; no whitespace. Raises CanonicalizationError
    rather than emit something two verifiers could read differently.
    """
    if obj is None:
        return "null"
    if obj is True:
        return "true"
    if obj is False:
        return "false"
    if isinstance(obj, (int, float)):
        return _jcs_number(obj)
    if isinstance(obj, str):
        return _jcs_string(obj)
    if isinstance(obj, (list, tuple)):
        return "[" + ",".join(canonicalize(v) for v in obj) + "]"
    if isinstance(obj, dict):
        if not all(isinstance(k, str) for k in obj):
            raise CanonicalizationError("object member names must be strings")
        # UTF-16 code-unit order. For keys wholly below U+D800 (every record field name) that is str order.
        if all(k < "\ud800" and max(k, default="") < "\ud800" for k in obj):
            keys = sorted(obj)
        else:
            keys = sorted(obj, key=lambda k: k.encode("utf-16-be", "surrogatepass"))
        return "{" + ",".join(_jcs_string(k) + ":" + canonicalize(obj[k]) for k in keys) + "}"
    raise CanonicalizationError(f"not a JSON value: {type(obj).__name__}")


def loads_strict(text: str):
    """json.loads for records: rejects duplicate member names and NaN/Infinity (CanonicalizationError),
    and reads integers beyond 2**53 as the IEEE-754 double they denote.

    A duplicate name is a record two readers can read differently (first-wins against last-wins), so
    it is refused, not resolved.
    """
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise CanonicalizationError(f"duplicate member name {k!r}")
            out[k] = v
        return out

    def constant(name):
        raise CanonicalizationError(f"{name} is not JSON")

    def integer(lit):
        # A JSON number is an IEEE-754 double (RFC 8785 §3.2.2.3, RFC 7493): an integer literal beyond
        # 2**53 is read as the double it denotes, as every other JSON reader does.
        n = int(lit)
        return n if abs(n) <= 2 ** 53 else float(lit)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant, parse_int=integer)


def record_hash(prev_hash: str, record_without_hash: dict) -> str:
    """sha256(prev_hash + canonical form of the record), under the rule the record names in `hash_alg`.

    `rfc8785-sha256` (every record written from v0.4): `canonicalize`. No `hash_alg`: the legacy rule,
    `canonical_json`, so chains written before v0.4 still verify. Any other value is refused.
    """
    alg = record_without_hash.get("hash_alg") if isinstance(record_without_hash, dict) else None
    if alg is None:
        body = canonical_json(record_without_hash)
    elif alg == HASH_ALG:
        body = canonicalize(record_without_hash)
    else:
        raise CanonicalizationError(f"unknown hash_alg {alg!r}")
    return hashlib.sha256((prev_hash + body).encode()).hexdigest()


def expected_under_v04(decisions: list[dict]) -> list[dict]:
    """A frozen fixture's expected decisions, read under contracts v0.4 #1.

    The frozen beds (a) v2 and v3 were frozen under v0.2.1 and v0.3, where a window breach was
    `SUSPEND` (rule 6). Under v0.4 the same call is `DENY` (rule 6, reason `budget.window`). Every
    `SUSPEND` a frozen fixture expects is a window breach (no fixture suspends a launcher any other
    way), so the mapping is mechanical. The fixture files stay untouched and keep their digests.
    """
    return [{**d, "outcome": "DENY"} if d.get("outcome") == "SUSPEND" and d.get("rule") == 6 else d
            for d in decisions]
