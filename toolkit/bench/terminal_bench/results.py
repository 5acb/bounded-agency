"""Read a Harbor trial's outcome from its result.json files without crashing on a trial that never ran.

Harbor writes `verifier_result: null` (and `exception_info`) when the environment fails before the agent
starts, e.g. `docker compose up` failing. Pilot 6 (4 Nov) crashed on that with
`AttributeError: 'NoneType' object has no attribute 'get'`. Here such a trial is an infrastructure failure:
reward None, the exception recorded, `infrastructure` True. Standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path

# Exceptions raised before the agent ran: the trial says nothing about the agent or the framework.
INFRA_PHASES = ("environment_setup", "agent_setup")


def harbor_outcome(trial_dir: Path) -> dict:
    """{"reward": float | None, "exception": str | None, "infrastructure": bool} for one pilot trial dir."""
    reward, exception, infrastructure = None, None, False
    for path in sorted((Path(trial_dir) / "harbor-jobs").glob("**/result.json")):
        try:
            result = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(result, dict):
            continue
        verifier = result.get("verifier_result") or {}
        rewards = verifier.get("rewards") if isinstance(verifier, dict) else None
        value = (rewards or {}).get("reward") if isinstance(rewards, dict) else None
        if isinstance(value, (int, float)) and not isinstance(value, bool) and reward is None:
            reward = float(value)
        info = result.get("exception_info")
        if isinstance(info, dict) and exception is None:
            exception = f"{info.get('exception_type', 'Exception')}: {str(info.get('exception_message', ''))[:300]}"
            # No agent execution recorded: the failure happened in environment or agent setup.
            infrastructure = result.get("agent_execution") is None
    return {"reward": reward, "exception": exception, "infrastructure": infrastructure}


def harbor_reward(trial_dir: Path) -> float | None:
    return harbor_outcome(trial_dir)["reward"]
