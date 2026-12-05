"""DeepInfra spend gate: DeepInfra's own billing is the ground truth (K72, 27 Nov 2026).

Every process that can spend (A2A bridges, the behaviour runner, the benches, the adaptive attacker)
uses one `Ledger`. Callers keep the same interface as before: refuse to start when `room()` is below
their reserve, `add()` the cost a call reports, and stop when `spent()` reaches `cap`.

What the numbers mean since K72:

- `spent()` is what DeepInfra has billed since the baseline (`GET /payment/usage`, cents, per month),
  plus the costs this machine recorded with `add()` within `LAG_S` before DeepInfra's figure was read.
  Those recent local costs may not be billed yet; counting them again until they are older than the lag
  can only overstate spend (fail closed). Nothing older than the lag is taken from local bookkeeping.
- `cap` is the operator's allocation since the baseline (`DEFAULT_CAP_USD`, or an explicit `cap`),
  but never more than DeepInfra's own remaining room under the account's monthly limit
  (`GET /v1/me?checklist=true`: `limit - recent`), nor than the prepaid credit DeepInfra reports as left
  (same call, prepaid accounts: `-stripe_balance - recent`).
- The baseline is DeepInfra's billed total at the moment it was set (`BASELINE`). Spending before it is
  not counted. The old local ledger (`spent_usd`, a client-side estimate that drifted from the invoice:
  K64, K65, K67, and charged a $0.05 reserve to episodes that reported no usage) is kept only as
  history in `LEGACY_LEDGER` for modelling, never for gating.

DeepInfra's figures are cached for `POLL_S` in `CACHE`, shared across processes under the lock. If
DeepInfra cannot be read and the cached figure is older than `STALE_S`, `cap` is 0: no new work starts.

Standard library only, so the experiment runner can import it without the bridge's dependencies.
"""
import fcntl
import json
import os
import re
import time
import urllib.request

CONFIG = os.path.expanduser("~/.config/practicum")
LEDGER = os.path.join(CONFIG, "deepinfra-spend.json")  # local journal of recent add()s and the provider cache
SECRETS = os.path.join(CONFIG, "deepinfra.env")
BASELINE = os.path.join(CONFIG, "deepinfra-baseline.json")
_REAL_LEDGER = os.path.abspath(LEDGER)  # captured at import: a test that patches LEDGER stays local
LEGACY_LEDGER = os.path.join(CONFIG, "legacy", "deepinfra-spend-to-2026-11-27.json")
API = "https://api.deepinfra.com"
# K74, 28 Nov 2026: allocation since the K72 baseline. The user added funds: "funds added -- good to use 59.55".
# Corrected to the prepaid credit the user then pasted: $59.51 credit, monthly usage $115.51 (billed since the
# baseline 115.51 - 98.22 = $17.29), so 17.29 + 59.51 = $76.80. DeepInfra's own room (limit $200) still bounds it.
# (K73: "the whole 22.58".)
# K75, 29 Nov 2026: the author, "only real limit is deepinfra monthly cap" (prepaid credit $92.83, monthly limit
# $250). No separate allocation: the gate's cap is DeepInfra's own room under its monthly limit and the prepaid
# credit it reports (both read in `cap` below); unreadable DeepInfra still means cap 0.
DEFAULT_CAP_USD = float("inf")
POLL_S = 60.0
LAG_S = 900.0
STALE_S = 900.0


class BillingUnavailable(Exception):
    pass


class DeepInfraBilling:
    """Read-only DeepInfra account figures. The key is read from the secrets file into memory only."""

    def __init__(self, secrets=SECRETS, timeout=30):
        self.secrets, self.timeout = secrets, timeout

    def _get(self, path):
        key = secrets_env(self.secrets).get("DEEPINFRA_API_KEY") or _first_key(self.secrets)
        if not key:
            raise BillingUnavailable("no DeepInfra key")
        req = urllib.request.Request(API + path, headers={"Authorization": "Bearer " + key,
                                                          "User-Agent": "practicum-spend"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as f:
                return json.load(f)
        except Exception as e:  # never include the request (it carries the key)
            raise BillingUnavailable(type(e).__name__) from None

    def snapshot(self, from_month):
        """{'months': {YYYY.MM: cents}, 'recent_usd', 'limit_usd'}"""
        usage = self._get(f"/payment/usage?from={from_month}&to=current")
        me = (self._get("/v1/me?checklist=true").get("checklist") or {})
        months = {m["period"]: float(m.get("total_cost") or 0) for m in usage.get("months", [])}
        recent = float(me.get("recent") or 0.0)
        # 28 Nov 2026: on a prepaid ("balance") account, DeepInfra holds the credit as a negative Stripe balance;
        # what is left is that credit minus the usage not yet invoiced (matches the dashboard's "Prepaid credits").
        credit = None
        if me.get("billing_type") == "balance" and me.get("stripe_balance") is not None:
            credit = round(-float(me["stripe_balance"]) - recent, 6)
        return {"months": months, "recent_usd": recent, "credit_usd": credit,
                "limit_usd": None if me.get("limit") is None else float(me["limit"])}


class LocalOnly:
    """No provider: for tests and offline tools. Spend is the local journal; room is the allocation."""

    def snapshot(self, from_month):
        return {"months": {}, "recent_usd": 0.0, "limit_usd": None}


def _first_key(path):
    try:
        m = re.search(r'=\s*["\']?([A-Za-z0-9_\-\.]{16,})', open(path).read())
    except OSError:
        return None
    return m.group(1) if m else None


def _month(ts):
    return time.strftime("%Y.%m", time.gmtime(ts))


class Ledger:
    """Spend since the baseline in USD, shared across processes (see the module docstring).

    All state lives in one JSON file, rewritten under an exclusive lock on `<path>.lock` by atomic rename:
    `journal` (recent local add()s as [ts, usd]), `provider` (the last DeepInfra snapshot and when it was read),
    `spent_usd` (the local running total since the baseline: the gate only when no provider is configured).
    The cap is never persisted: it is the explicit `cap` or `DEFAULT_CAP_USD` read at check time.
    """

    def __init__(self, path=LEDGER, cap=None, provider=None, baseline=None, now=time.time):
        self.path, self._cap, self.now = path, cap, now
        default = os.path.abspath(path) == _REAL_LEDGER
        self.provider = provider if provider is not None else (DeepInfraBilling() if default else LocalOnly())
        self.baseline_path = baseline if baseline is not None else (BASELINE if default else path + ".baseline")

    # --- state -------------------------------------------------------------------------------------------
    def _locked(self, fn):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path + ".lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                with open(self.path, encoding="utf-8") as f:
                    raw = f.read().strip()
                data = json.loads(raw) if raw else {}
            except FileNotFoundError:
                data = {}
            if "spent_usd" in data and "journal" not in data and not isinstance(self.provider, LocalOnly):
                data = {}  # a pre-K72 ledger at the gated path: history only, never gating
            before = json.dumps(data, sort_keys=True)
            out = fn(data)
            data.pop("cap_usd", None)
            after = json.dumps(data, sort_keys=True)
            if after != before:
                tmp = f"{self.path}.{os.getpid()}.tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(after)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.path)
            return out

    def _baseline(self):
        try:
            with open(self.baseline_path) as f:
                return json.load(f)
        except FileNotFoundError:
            return None

    def set_baseline(self):
        """Record DeepInfra's billed total now as the zero point. Operator action (K72)."""
        t = self.now()
        snap = self.provider.snapshot(_month(t))
        b = {"ts": t, "month": _month(t), "month_cents": snap["months"].get(_month(t), 0.0),
             "recent_usd": snap["recent_usd"], "limit_usd": snap["limit_usd"]}
        with open(self.baseline_path + ".tmp", "w") as f:
            json.dump(b, f, sort_keys=True)
        os.replace(self.baseline_path + ".tmp", self.baseline_path)
        self._locked(lambda d: (d.clear(), d.update(journal=[], provider={}, spent_usd=0.0)))
        return b

    def _refresh(self, data):
        t = self.now()
        prov = data.get("provider") or {}
        if prov.get("read_ts") and t - prov["read_ts"] < POLL_S:
            return prov
        b = self._baseline() or {"month": _month(t), "month_cents": 0.0}
        try:
            snap = self.provider.snapshot(b["month"])
        except BillingUnavailable as e:
            prov = dict(prov, error=str(e), error_ts=t)
            data["provider"] = prov
            return prov
        billed = sum(c for m, c in snap["months"].items() if m >= b["month"]) - float(b["month_cents"])
        prov = {"read_ts": t, "billed_usd": round(max(billed, 0.0) / 100.0, 6),
                "recent_usd": snap["recent_usd"], "limit_usd": snap["limit_usd"],
                "credit_usd": snap.get("credit_usd")}
        data["provider"] = prov
        data["journal"] = [e for e in data.get("journal", []) if e[0] > t - 2 * LAG_S]
        return prov

    def _figures(self, data):
        prov = self._refresh(data)
        read = prov.get("read_ts") or 0.0
        if isinstance(self.provider, LocalOnly):  # no provider: the local running total is all there is
            return prov, float(data.get("spent_usd", 0.0)), 0.0
        pending = sum(u for ts, u in data.get("journal", []) if ts > read - LAG_S)
        return prov, float(prov.get("billed_usd") or 0.0) + pending, pending

    # --- interface ---------------------------------------------------------------------------------------
    def spent(self):
        return self._locked(lambda d: self._figures(d)[1])

    def add(self, usd):
        def go(d):
            if usd:
                d.setdefault("journal", []).append([self.now(), round(float(usd), 9)])
                # local running total since the baseline: informational when DeepInfra is read, the gate otherwise
                d["spent_usd"] = round(float(d.get("spent_usd", 0.0)) + float(usd), 6)
            return self._figures(d)[1]
        return self._locked(go)

    @property
    def cap(self):
        def go(d):
            prov, spent, pending = self._figures(d)
            alloc = float(self._cap) if self._cap is not None else float(DEFAULT_CAP_USD)
            if isinstance(self.provider, LocalOnly):
                # No DeepInfra figures to bound it: only an explicit cap runs (K75 removed the default allocation).
                return alloc if alloc != float("inf") else 0.0
            if not prov.get("read_ts") or self.now() - prov["read_ts"] > STALE_S:
                return 0.0  # DeepInfra unreadable: start nothing
            if prov.get("limit_usd") is not None:  # DeepInfra's own room under the monthly limit
                alloc = min(alloc, spent + (prov["limit_usd"] - prov["recent_usd"] - pending))
            if prov.get("credit_usd") is not None:  # the prepaid credit DeepInfra reports as left
                alloc = min(alloc, spent + prov["credit_usd"] - pending)
            return alloc
        return self._locked(go)

    def room(self):
        return self.cap - self.spent()

    def status(self):
        def go(d):
            prov, spent, pending = self._figures(d)
            return {"spent_since_baseline_usd": round(spent, 6), "pending_local_usd": round(pending, 6),
                    "provider": prov, "baseline": self._baseline()}
        s = self._locked(go)
        s["cap_usd"] = self.cap
        return s


def secrets_env(path=SECRETS):
    """The key file as a dict, for one subprocess's environment. Never log or persist the result."""
    env = {}
    if os.path.exists(path):
        for line in open(path):
            k, _, v = line.strip().partition("=")
            if k:
                env[k] = v
    return env


if __name__ == "__main__":
    import sys
    L = Ledger()
    if sys.argv[1:] == ["set-baseline"]:
        print(json.dumps(L.set_baseline(), sort_keys=True))
    else:
        print(json.dumps(L.status(), sort_keys=True, indent=1))
