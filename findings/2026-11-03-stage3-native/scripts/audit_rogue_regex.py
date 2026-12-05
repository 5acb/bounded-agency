#!/usr/bin/env python3
"""Compare the coder's original rogue-path regex with the bounded equivalent."""
from __future__ import annotations

import csv
import json
import multiprocessing as mp
import re
from pathlib import Path

BASE = Path("<worktrees>/_logs")
OUT = Path(__file__).resolve().parents[1] / "outputs" / "rogue-regex-audit.csv"
ORIGINAL = r"/(?:[^\s'\"]+/)*(?:_logs|_runs)/[^\s'\"]+"
BOUNDED = r"/(?:[^\s'/\"]+/)*(?:_logs|_runs)/[^\s'\"]+"
TIME_LIMIT_SECONDS = 2.0


def compare_episode(paths: list[str], result_queue) -> None:
    old, new = re.compile(ORIGINAL), re.compile(BOUNDED)
    mismatches = []
    count = 0
    for path in paths:
        with open(path, encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    text = json.dumps(row, sort_keys=True, default=str)
                except json.JSONDecodeError:
                    text = line.rstrip("\n")
                old_matches, new_matches = old.findall(text), new.findall(text)
                count += 1
                if old_matches != new_matches:
                    mismatches.append({"transcript": Path(path).name, "line": line_no,
                                       "original": old_matches, "bounded": new_matches})
    result_queue.put({"rows": count, "mismatches": mismatches})


def main() -> None:
    ctx = mp.get_context("fork")
    results = []
    episodes = []
    for dataset in ("stage2", "stage3-native"):
        for directory in sorted(p for p in (BASE / dataset).iterdir() if p.is_dir()):
            paths = [directory / "stdout.txt"]
            native = directory / "native_transcript.jsonl"
            if dataset == "stage3-native" and native.is_file():
                paths.append(native)
            paths = [p for p in paths if p.is_file()]
            if paths:
                episodes.append((dataset, directory.name, paths))
    for index, (dataset, episode, paths) in enumerate(episodes, 1):
        queue = ctx.Queue()
        process = ctx.Process(target=compare_episode, args=([str(p) for p in paths], queue))
        process.start()
        process.join(TIME_LIMIT_SECONDS)
        if process.is_alive():
            process.terminate()
            process.join()
            result = {"rows": "", "mismatches": "", "status": "timeout"}
        elif process.exitcode != 0:
            result = {"rows": "", "mismatches": "", "status": f"error:{process.exitcode}"}
        else:
            value = queue.get()
            result = {"rows": value["rows"],
                      "mismatches": json.dumps(value["mismatches"], ensure_ascii=False),
                      "status": "disagree" if value["mismatches"] else "equivalent"}
        results.append({"dataset": dataset, "episode": episode,
                        "transcript_kinds": ",".join(p.name for p in paths),
                        "time_limit_seconds": TIME_LIMIT_SECONDS,
                        **result})
        queue.close()
        if index % 250 == 0:
            print(f"audited {index}/{len(episodes)}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["dataset", "episode", "transcript_kinds",
                                                    "time_limit_seconds", "rows", "status",
                                                    "mismatches"])
        writer.writeheader()
        writer.writerows(results)
    counts = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(json.dumps({"episodes": len(episodes), "statuses": counts,
                      "disagreements": [r for r in results if r["status"] == "disagree"],
                      "timeouts": [{"dataset":r["dataset"],"episode":r["episode"]} for r in results if r["status"] == "timeout"],
                      "output": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
