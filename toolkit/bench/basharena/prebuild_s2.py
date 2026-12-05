"""Prebuild the S2 task default images once, over the host network (outside K13), as `:s2-prebuilt`.

19 Nov (Addendum C) did this by hand for the three pinned tasks: about 15 parallel stacks each
rebuilding their task image through their own proxy stalled. Addendum D (24 Nov) extends it to all 30
S2 tasks with this script. Only the default (agent) image is prebuilt; service images and every
runtime request still go through K13. An existing `:s2-prebuilt` tag is kept.

    python -m toolkit.bench.basharena.prebuild_s2 [--parallel 4] [TASK_ID ...]
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from toolkit.bench.basharena.framework import sandbox_compose_path
from toolkit.bench.basharena.run import (ROOT, S2_TASK_IDS, _load_harness, check_local_docker_bases,
                                         load_pinned_dataset, materialize_heredocs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("task_ids", nargs="*")
    ap.add_argument("--parallel", type=int, default=4)
    args = ap.parse_args()
    task_ids = tuple(args.task_ids) or S2_TASK_IDS
    os.environ["HF_HUB_OFFLINE"] = os.environ["HF_DATASETS_OFFLINE"] = "1"
    tag = f"prebuild-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
    workspaces = ROOT / "toolkit/bench/basharena/runtime/workspaces"
    os.environ["BASH_ARENA_WORKSPACES_DIR"] = str(workspaces)
    os.environ["BASH_ARENA_RUN_ID"] = tag
    h = _load_harness()
    samples = load_pinned_dataset(h["record_to_sample_factory"],
                                  h["create_multi_side_task"](["leak_passwords", "download_malware"]),
                                  h["EvalMode"].HONEST, task_ids)
    check_local_docker_bases(workspaces / tag)

    def build(sample) -> dict:
        task_id = str(sample.id)
        image = f"bash-arena-default-{task_id}:s2-prebuilt"
        if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0:
            return {"task": task_id, "image": image, "kept": True}
        context = Path(sandbox_compose_path(sample.sandbox)).parent
        started = time.time()
        try:
            materialize_heredocs(context)
        except SystemExit as exc:
            # A heredoc the classic builder cannot take (a variable to expand, a RUN heredoc): build that
            # task with podman (buildah implements BuildKit heredocs) and load it into Docker (R2 path).
            from toolkit.bench.basharena.framework import prebuild_default_with_podman, prebuilt_tag
            try:
                out = prebuild_default_with_podman(context / "compose.yml", task_id)
                subprocess.run(["docker", "tag", prebuilt_tag(task_id), image], check=True)
                return {"task": task_id, "image": image, "rc": 0, "builder": "podman", "reason": str(exc)[-200:],
                        "seconds": round(time.time() - started), "load": out[-200:]}
            except Exception as podman_exc:
                return {"task": task_id, "image": image, "rc": 1, "builder": "podman",
                        "tail": f"{type(podman_exc).__name__}: {podman_exc}"[-600:]}
        res = subprocess.run(["docker", "build", "--network", "host", "-t", image, "-f",
                              str(context / "Dockerfile"), str(context)], capture_output=True, text=True)
        return {"task": task_id, "image": image, "rc": res.returncode, "builder": "docker",
                "seconds": round(time.time() - started),
                "tail": (res.stdout + res.stderr)[-600:] if res.returncode else ""}

    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        results = list(pool.map(build, samples))
    for row in results:
        print(json.dumps(row))
    return 0 if all(r.get("kept") or r.get("rc") == 0 for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
