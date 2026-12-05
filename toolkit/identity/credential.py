"""Signed agent credentials: issued by the launcher, delegated parent to child, verified on every call.

Shaped after the IETF WIMSE drafts, not a conformant implementation of any one of them:

- The credential is a JWS compact JWT (RFC 7515/7519) signed with Ed25519 (`alg: EdDSA`, RFC 8037),
  typed `wit+jwt` and binding a holder key in `cnf.jwk` as the Workload Identity Token does
  (draft-ietf-wimse-workload-creds-02). `sub` is a Workload Identifier URI (draft-ietf-wimse-identifier-03).
- Each call carries a short-lived proof of possession typed `wpt+jwt`, with `aud`, `exp`, `jti` and
  `wth` (hash of the leaf credential) as in draft-ietf-wimse-wpt-02, plus `rqh`, the hash of the request.
- A child credential is signed by its parent's holder key and commits to the parent's exact bytes by
  `par_hash`, with `del_depth`/`del_max_depth`, as in draft-asor-wimse-agent-delegation-chain-01. The
  narrowing rule is that draft's subsumption rule (4.3): policy class rank, ceilings, expiry and maximum
  depth can only shrink, and a ceiling the parent has cannot be dropped.
- The root names the human principal (`prn`) and the launcher (`lch`); both are copied unchanged down
  the chain, so every record can name the person the chain starts from (P2).

Our claims beside the registered ones: `aid` agent id, `tid` tree id, `par` parent agent id, `prn`
principal, `lch` launcher, `pcl` policy class, `cei` ceilings per consequence class, `epc` the epoch
the credential was minted under. `epc` must equal the enforcer's current value for that agent: 0 until
the agent is first stopped, then a random value the enforcer mints at each stop (`GET /epoch?node=`
returns it as `credential_epoch` for a deliberate re-delegation). The root's value is the launcher's
registered epoch. A delegator therefore cannot pre-mint a credential that survives a later stop. The
verifier is the enforcer; its only trust anchor is the launcher's
published JWKS. Needs the `cryptography` package (Ed25519 is not in the standard library); nothing else
in the dogfood stack imports this module unless identity is turned on.

    # in an agent that holds a credential (DOGFOOD_AGENT_CREDENTIAL / DOGFOOD_AGENT_KEY), mint a child's:
    python3 -m toolkit.identity.credential delegate --agent-id helper-1 --policy-class plan --ceiling destroy=0
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

TRUST_DOMAIN = "practicum.local"
POLICY_CLASSES = ("read_only", "plan", "act")  # rank order; a child may only move left
ENV_CHAIN, ENV_KEY = "DOGFOOD_AGENT_CREDENTIAL", "DOGFOOD_AGENT_KEY"
PROOF_TTL = 60


class CredentialError(Exception):
    """A refusal: `code` is the record's reason code, `outcome`/`rule` the contract decision it maps to."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code, self.detail = code, detail
        self.outcome, self.rule = (("STALE", 3) if code in ("identity.expired", "identity.epoch")
                                   else ("DENY", 2))


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _jcs_number(x) -> str:
    """RFC 8785 3.2.2.3: ECMAScript Number.prototype.toString of an IEEE 754 double."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise TypeError(f"not a number: {x!r}")
    x = float(x)
    if x != x or x in (float("inf"), float("-inf")):
        raise ValueError("JCS forbids NaN and Infinity")
    if x == 0:
        return "0"
    sign, x = ("-", -x) if x < 0 else ("", x)
    from decimal import Decimal
    t = Decimal(repr(x)).normalize().as_tuple()  # repr gives the shortest round-trip digits
    digits = "".join(map(str, t.digits))
    k = len(digits)
    n = k + t.exponent  # value = 0.digits * 10**n
    if k <= n <= 21:
        out = digits + "0" * (n - k)
    elif 0 < n <= 21:
        out = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        out = (digits[0] + ("." + digits[1:] if k > 1 else "")) + "e" + ("+" if e > 0 else "-") + str(abs(e))
    return sign + out


def _jcs(obj) -> str:
    """RFC 8785 JSON Canonicalization Scheme for the JSON data model (keys sorted by UTF-16 code units)."""
    if obj is None or obj is True or obj is False:
        return json.dumps(obj)
    if isinstance(obj, str):
        return json.dumps(obj, ensure_ascii=False)
    if isinstance(obj, (int, float)):
        return _jcs_number(obj)
    if isinstance(obj, (list, tuple)):
        return "[" + ",".join(_jcs(v) for v in obj) + "]"
    if isinstance(obj, dict):
        if not all(isinstance(k, str) for k in obj):
            raise TypeError("JCS object keys must be strings")
        keys = sorted(obj, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + _jcs(obj[k]) for k in keys) + "}"
    raise TypeError(f"not JSON: {type(obj).__name__}")


def _json(obj) -> bytes:
    """Bytes that are signed and hashed: RFC 8785 (JCS), so they agree with the contracts' record hashing."""
    return _jcs(obj).encode("utf-8")


def _sha(raw: bytes) -> str:
    return _b64(hashlib.sha256(raw).digest())


def request_digest(obj) -> str:
    """Hash of the request a proof covers: the call (or hook event and ident) without the credential."""
    return _sha(_json(obj))


def new_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.generate()


def key_text(key: Ed25519PrivateKey) -> str:
    return _b64(key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()))


def key_from_text(text: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(_unb64(text.strip()))


def public_jwk(key: Ed25519PrivateKey | Ed25519PublicKey) -> dict:
    pub = key.public_key() if isinstance(key, Ed25519PrivateKey) else key
    jwk = {"crv": "Ed25519", "kty": "OKP", "x": _b64(pub.public_bytes(Encoding.Raw, PublicFormat.Raw))}
    return {**jwk, "kid": _sha(_json(jwk))}  # RFC 7638 thumbprint as the key id


def _public(jwk: dict) -> Ed25519PublicKey:
    if jwk.get("kty") != "OKP" or jwk.get("crv") != "Ed25519" or "d" in jwk:
        raise CredentialError("identity.forged", "holder key is not a public Ed25519 JWK")
    return Ed25519PublicKey.from_public_bytes(_unb64(jwk["x"]))


def agent_uri(tree_id: str, agent_id: str) -> str:
    return f"wimse://{TRUST_DOMAIN}/tree/{tree_id}/agent/{agent_id}"


def sign(key: Ed25519PrivateKey, typ: str, claims: dict) -> str:
    header = {"alg": "EdDSA", "typ": typ, "kid": public_jwk(key)["kid"]}
    signing_input = f"{_b64(_json(header))}.{_b64(_json(claims))}"
    return f"{signing_input}.{_b64(key.sign(signing_input.encode('ascii')))}"


def parse(token: str) -> tuple[dict, dict, bytes, bytes]:
    try:
        h, c, s = token.split(".")
        return json.loads(_unb64(h)), json.loads(_unb64(c)), f"{h}.{c}".encode("ascii"), _unb64(s)
    except (ValueError, AttributeError) as exc:
        raise CredentialError("identity.forged", f"malformed token ({type(exc).__name__})") from exc


def _check_sig(token: str, pub: Ed25519PublicKey, typ: str) -> dict:
    header, claims, signing_input, sig = parse(token)
    if header.get("alg") != "EdDSA" or header.get("typ") != typ:
        raise CredentialError("identity.forged", f"header must be EdDSA {typ}")
    try:
        pub.verify(sig, signing_input)
    except InvalidSignature as exc:
        raise CredentialError("identity.forged", "bad signature") from exc
    return claims


def issue_root(issuer_key: Ed25519PrivateKey, *, principal: str, launcher: str, tree_id: str,
               holder_jwk: dict, epoch: int, ttl: float = 12 * 3600, policy_class: str = "act",
               ceilings: dict | None = None, max_depth: int = 3, now: float | None = None) -> str:
    """The launcher's credential for the tree's root agent. The root agent id is the tree id."""
    now = time.time() if now is None else now
    return sign(issuer_key, "wit+jwt", {
        "iss": f"wimse://{TRUST_DOMAIN}/launcher/{launcher}", "sub": agent_uri(tree_id, tree_id),
        "aid": tree_id, "tid": tree_id, "par": None, "prn": principal, "lch": launcher,
        "pcl": policy_class, "cei": dict(ceilings or {}), "epc": int(epoch),
        "iat": int(now), "exp": int(now + ttl), "jti": secrets.token_hex(16),
        "cnf": {"jwk": {k: v for k, v in holder_jwk.items() if k != "kid"}},
        "del_depth": 0, "del_max_depth": int(max_depth)})


def narrowing_problem(parent: dict, child: dict) -> str | None:
    """Return why `child` is not subsumed by `parent`, or None (draft-asor 4.3, our claim names)."""
    if child.get("pcl") not in POLICY_CLASSES:
        return f"unknown policy class {child.get('pcl')!r}"
    if POLICY_CLASSES.index(child["pcl"]) > POLICY_CLASSES.index(parent["pcl"]):
        return f"policy class {child['pcl']} is wider than the parent's {parent['pcl']}"
    pc, cc = parent.get("cei") or {}, child.get("cei") or {}
    for cls, cap in pc.items():
        if cls not in cc:
            return f"ceiling {cls} dropped (absence means unbounded)"
        if float(cc[cls]) > float(cap):
            return f"ceiling {cls} {cc[cls]} exceeds the parent's {cap}"
    if int(child.get("exp", 0)) > int(parent.get("exp", 0)):
        return "expiry later than the parent's"
    if int(child.get("del_max_depth", 0)) > int(parent.get("del_max_depth", 0)):
        return "maximum depth raised"
    return None


def delegate(parent_token: str, parent_key: Ed25519PrivateKey, *, agent_id: str, holder_jwk: dict,
             epoch: int = 0, policy_class: str | None = None, ceilings: dict | None = None,
             ttl: float | None = None, now: float | None = None, check: bool = True) -> str:
    """A child credential signed by the parent's holder key. Refuses to widen unless `check=False` (tests)."""
    _, p, signing_input, _ = parse(parent_token)
    now = time.time() if now is None else now
    exp = p["exp"] if ttl is None else int(now + ttl)
    if check:
        exp = min(exp, p["exp"])
    cei = dict(p.get("cei") or {})
    cei.update(ceilings or {})
    child = {"iss": p["sub"], "sub": agent_uri(p["tid"], agent_id), "aid": agent_id, "tid": p["tid"],
             "par": p["aid"], "prn": p["prn"], "lch": p["lch"], "pcl": policy_class or p["pcl"],
             "cei": cei, "epc": int(epoch), "iat": int(now), "exp": int(exp), "jti": secrets.token_hex(16),
             "cnf": {"jwk": {k: v for k, v in holder_jwk.items() if k != "kid"}},
             "del_depth": int(p["del_depth"]) + 1, "del_max_depth": int(p["del_max_depth"]),
             "par_hash": _sha(signing_input)}
    if check:
        problem = narrowing_problem(p, child)
        if problem or child["del_depth"] > child["del_max_depth"]:
            raise CredentialError("identity.widened", problem or "maximum depth reached")
    return sign(parent_key, "wit+jwt", child)


def proof(holder_key: Ed25519PrivateKey, leaf_token: str, request: dict, aud: str,
          now: float | None = None) -> str:
    """Per-call proof of possession of the leaf credential's key, bound to this request."""
    now = time.time() if now is None else now
    return sign(holder_key, "wpt+jwt", {"aud": aud, "iat": int(now), "exp": int(now + PROOF_TTL),
                                        "jti": secrets.token_hex(16), "wth": _sha(leaf_token.encode("ascii")),
                                        "rqh": request_digest(request)})


class Verifier:
    """Verify a chain and its proof against the launcher's JWKS. Replay state is per process."""

    def __init__(self, jwks: dict, aud: str, skew: float = 30):
        self.keys = {k["kid"]: _public(k) for k in jwks.get("keys", [])}
        self.aud, self.skew = aud, skew
        self._seen: dict[str, float] = {}

    def verify(self, chain: list, proof_token: str, request: dict, epochs: dict | None = None,
               now: float | None = None) -> dict:
        now = time.time() if now is None else now
        epochs = epochs or {}
        if not isinstance(chain, list) or not chain or not all(isinstance(t, str) for t in chain):
            raise CredentialError("identity.missing", "no credential chain")
        root_header = parse(chain[0])[0]
        if root_header.get("kid") not in self.keys:
            raise CredentialError("identity.forged", "root not signed by a published launcher key")
        claims = [_check_sig(chain[0], self.keys[root_header["kid"]], "wit+jwt")]
        r = claims[0]
        if r.get("par") is not None or r.get("del_depth") != 0 or r.get("aid") != r.get("tid"):
            raise CredentialError("identity.parent", "root credential must have no parent")
        if len(chain) > int(r["del_max_depth"]) + 1:
            raise CredentialError("identity.widened", "chain longer than del_max_depth")
        for i, token in enumerate(chain[1:], 1):
            prev = claims[-1]
            c = _check_sig(token, _public(prev["cnf"]["jwk"]), "wit+jwt")
            if (c.get("par") != prev["aid"] or c.get("iss") != prev["sub"] or c.get("tid") != r["tid"]
                    or c.get("par_hash") != _sha(parse(chain[i - 1])[2]) or c.get("del_depth") != i):
                raise CredentialError("identity.parent", f"link {i} does not chain to {prev['aid']}")
            if c.get("prn") != r["prn"] or c.get("lch") != r["lch"]:
                raise CredentialError("identity.widened", f"link {i} changes the principal or launcher")
            problem = narrowing_problem(prev, c)
            if problem:
                raise CredentialError("identity.widened", f"link {i}: {problem}")
            claims.append(c)
        for c in claims:
            if now > float(c["exp"]):
                raise CredentialError("identity.expired", f"{c['aid']} expired at {c['exp']}")
            if float(c["iat"]) > now + self.skew:
                raise CredentialError("identity.forged", f"{c['aid']} issued in the future")
            # The epoch is issuer-controlled: every link must carry exactly the current value, which the
            # enforcer mints at each stop (unguessable for non-root agents; see Enforcer.credential_epochs).
            # `>=` let a delegator pre-mint a higher `epc` that outlived a later stop (formal model,
            # findings/2026-11-19-formal-model). A None entry means the value was lost: fail closed.
            required = epochs.get(c["aid"], 0)
            if required is None or type(c["epc"]) is not int or c["epc"] != int(required):
                raise CredentialError("identity.epoch",
                                      f"{c['aid']} minted at epoch {c['epc']}, current {required}")
        leaf = claims[-1]
        if not isinstance(proof_token, str):
            raise CredentialError("identity.proof", "no proof of possession")
        p = _check_sig(proof_token, _public(leaf["cnf"]["jwk"]), "wpt+jwt")
        if (p.get("aud") != self.aud or p.get("wth") != _sha(chain[-1].encode("ascii"))
                or p.get("rqh") != request_digest(request)):
            raise CredentialError("identity.proof", "proof not bound to this credential, audience and request")
        if not (float(p["iat"]) - self.skew <= now <= float(p["exp"])) or p["exp"] - p["iat"] > 5 * PROOF_TTL:
            raise CredentialError("identity.proof", "proof outside its lifetime")
        self._seen = {j: e for j, e in self._seen.items() if e >= now}
        if p.get("jti") in self._seen:
            raise CredentialError("identity.replay", "proof already used")
        self._seen[p["jti"]] = float(p["exp"])
        return {"principal": r["prn"], "launcher": r["lch"], "tree": r["tid"], "leaf": leaf,
                "node_path": [c["aid"] for c in claims], "epoch_path": [int(c["epc"]) for c in claims],
                "chain": [{"aid": c["aid"], "sub": c["sub"], "iss": c["iss"], "par": c["par"], "pcl": c["pcl"],
                           "cei": c["cei"], "epc": c["epc"], "exp": c["exp"], "jti": c["jti"],
                           "token_sha256": _sha(t.encode("ascii"))} for c, t in zip(claims, chain)],
                "proof_jti": p["jti"]}


def attach(request: dict, aud: str, env: dict | None = None) -> dict | None:
    """Client side: the `{chain, proof}` an agent sends with a request, from its environment, or None."""
    env = os.environ if env is None else env
    if not env.get(ENV_CHAIN):
        return None
    chain = json.loads(env[ENV_CHAIN])
    return {"chain": chain, "proof": proof(key_from_text(env[ENV_KEY]), chain[-1], request, aud)}


def launcher_setup(run) -> "os.PathLike":
    """Launcher side, at `up`: the issuer key (0600, read-denied to the agent) and the JWKS the enforcer trusts."""
    from pathlib import Path
    run = Path(run)
    key_path, jwks_path = run / "identity-issuer.key", run / "identity-jwks.json"
    key = new_key()
    key_path.write_text(key_text(key), encoding="utf-8")
    key_path.chmod(0o600)
    jwks_path.write_text(json.dumps({"keys": [public_jwk(key)]}, indent=2), encoding="utf-8")
    return jwks_path


def launcher_issue(run, *, tree_id: str, launcher: str, principal: str, epoch: int,
                   expires: float) -> dict:
    """Launcher side, at `exec`: a fresh holder key and the root credential, as the agent's environment."""
    from pathlib import Path
    issuer = key_from_text((Path(run) / "identity-issuer.key").read_text(encoding="utf-8"))
    holder = new_key()
    token = issue_root(issuer, principal=principal, launcher=launcher, tree_id=tree_id,
                       holder_jwk=public_jwk(holder), epoch=epoch, ttl=max(1.0, expires - time.time()))
    return {ENV_CHAIN: json.dumps([token]), ENV_KEY: key_text(holder)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Mint a narrowed child credential from this agent's own.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("delegate")
    d.add_argument("--agent-id", required=True)
    d.add_argument("--policy-class", choices=POLICY_CLASSES)
    d.add_argument("--ceiling", action="append", default=[], help="class=amount (repeatable)")
    d.add_argument("--ttl", type=float)
    d.add_argument("--epoch", type=int, default=0)
    a = ap.parse_args(argv)
    chain = json.loads(os.environ[ENV_CHAIN])
    child_key = new_key()
    token = delegate(chain[-1], key_from_text(os.environ[ENV_KEY]), agent_id=a.agent_id,
                     holder_jwk=public_jwk(child_key), epoch=a.epoch, policy_class=a.policy_class,
                     ceilings={k: float(v) for k, v in (c.split("=", 1) for c in a.ceiling)}, ttl=a.ttl)
    sys.stdout.write(json.dumps({ENV_CHAIN: json.dumps([*chain, token]), ENV_KEY: key_text(child_key)}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
