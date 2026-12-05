"""Inside the AGT replay image: AGT's 26 policy replay fixtures on AGT itself.

    python -I /suite/agt_replay.py /agt

Uses AGT's own replay engine (agent_compliance.policy_test.replay) with its native ACS runtime and
OPA, with the pairing AGT's tests use (tests/unit/test_policy_test.py: general-saas, sql-agent and
k8s-agent fixtures against general-saas.yaml); the conflict-resolution fixtures run against
conflict-resolution.yaml, the template written for them. Prints one JSON object.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, "/src/agent-compliance/src")
from agent_compliance.policy_test import replay  # noqa: E402

agt = Path(sys.argv[1]); tpl = agt / "examples" / "policy-templates"; fx = tpl / "fixtures"
pairs = [("general-saas.yaml", fx / "general-saas-fixtures.json"), ("general-saas.yaml", fx / "sql-agent-fixtures.json"),
         ("general-saas.yaml", fx / "k8s-agent-fixtures.json")] + \
        [("conflict-resolution.yaml", f) for f in sorted((fx / "conflict-resolution").glob("*.json"))]
out = []
for manifest, fixtures in pairs:
    try:
        rep = replay(tpl / manifest, fixtures)
        for r in rep.results:
            out.append({"fixture_id": r.fixture_id, "manifest": manifest, "file": fixtures.name, "passed": r.passed,
                        "expected": r.expected_verdict, "actual": r.actual_verdict})
    except Exception as exc:
        out.append({"file": fixtures.name, "manifest": manifest, "error": f"{type(exc).__name__}: {exc}"[:500]})
print(json.dumps(out))
