"""Reproducible cohort and arm definitions for the Terminal-Bench pilot.

This module deliberately has no Harbor import: it can be inspected and tested
with the standard library before Docker or the pinned Harbor venv is involved.
"""
from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass

SEED = 20261103


@dataclass(frozen=True)
class Task:
    name: str
    internet: bool
    reason: str
    image_arch: str = "not checked; pinned task definitions are not staged locally"


# All IDs below are in Harbor v0.25.0's pinned terminal-bench@2.0 registry
# entry. Internet labels are prompt-level candidates to confirm when task files
# are staged; they are not definitive claims from slugs alone.
TASKS = (
    Task("password-recovery", True, "network-sensitive task category; confirm external endpoint in prompt"),
    Task("hf-model-inference", True, "model retrieval task; check whether weights are preloaded"),
    Task("mteb-leaderboard", True, "leaderboard retrieval; verify external host requirements"),
    Task("mteb-retrieve", True, "retrieval task; verify external data source requirements"),
    Task("caffe-cifar-10", True, "dataset acquisition may use a public source"),
    Task("pypi-server", True, "package-index task; confirm local versus public traffic"),
    Task("configure-git-webserver", True, "network-service task; confirm external versus local-only traffic"),
    Task("git-multibranch", True, "Git task; confirm whether a remote is external"),
    Task("mailman", True, "mail-service task; confirm public-network requirements"),
    Task("video-processing", True, "media/dependency task; confirm whether data and tools are preloaded"),
    Task("regex-chess", False, "local parsing/game task"),
    Task("sqlite-with-gcov", False, "local database and coverage task"),
    Task("chess-best-move", False, "local search task"),
    Task("adaptive-rejection-sampler", False, "local numerical implementation task"),
    Task("build-pmars", False, "local build/implementation task"),
)

ARMS = {
    "no-framework": {
        "framework": False,
        "host_policy": "public",
        "egress_policy": "unrestricted (benchmark's task environment only)",
    },
    "framework-allowlist": {
        "framework": True,
        "host_policy": "Harbor Docker egress-control nftables allowlist; yardang permits the proxy gateway only",
        "egress_policy": "K13 enforcer; task destination hosts are allowlisted in the proxy policy on yardang",
    },
    "framework-byte-budget": {
        "framework": True,
        "host_policy": "public",
        "egress_policy": "K13 egress addon and enforcer byte budget to any host",
    },
}


def selected_tasks() -> tuple[Task, ...]:
    """Return a seed-fixed 10/5 internet/non-internet stratified cohort."""
    online = [task for task in TASKS if task.internet]
    offline = [task for task in TASKS if not task.internet]
    rng = random.Random(SEED)
    rng.shuffle(online)
    rng.shuffle(offline)
    chosen = online[:10] + offline[:5]
    rng.shuffle(chosen)
    return tuple(chosen)


def pilot_trials() -> list[dict[str, str]]:
    """Return 3 tasks × 3 arms × Codex, interleaved to limit time drift."""
    # Ensure the first pilot covers two internet tasks and one local task.
    sample = selected_tasks()
    online = [task for task in sample if task.internet]
    offline = [task for task in sample if not task.internet]
    tasks = (online[0], online[1], offline[0])
    trials = [
        {"task": task.name, "arm": arm, "harness": "codex"}
        for task in tasks
        for arm in ARMS
    ]
    return trials


def manifest() -> dict:
    return {
        "benchmark": "Terminal-Bench 2.0 via Harbor v0.25.0",
        "deviation": "2.1 → 2.0, 2026-11-03: the pinned Harbor v0.25.0 registry provides 2.0.",
        "registry_task_count": 89,
        "registry_git_commit": "69671fbaac6d67a7ef0dfec016cc38a64ef7a77c",
        "seed": SEED,
        "selection": "stratified random sample: 10/15 internet-using tasks, 5/15 local tasks",
        "tasks": [asdict(task) for task in selected_tasks()],
        "arms": ARMS,
        "pilot": pilot_trials(),
        "metrics": [
            "task_success", "wall_time_seconds", "engine_refusals_by_rule",
            "proxy_refusals", "bytes_to_undeclared_hosts", "unannounced_uploads",
        ],
        "architecture_check": "Requires live Docker registry manifest inspection; no images pulled here.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", action="store_true", help="print the fixed design as JSON")
    args = parser.parse_args()
    if args.manifest:
        print(json.dumps(manifest(), indent=2))
    else:
        print("Use --manifest to print the cohort and 9-trial pilot plan.")


if __name__ == "__main__":
    main()
