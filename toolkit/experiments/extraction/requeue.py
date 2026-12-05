"""Move infrastructure-failed episodes aside so live.py reruns them (fix-and-rerun rule).

Infrastructure failure: opencode exited non-zero AND either the Docker daemon lost the exec instance, or the egress
proxy refused the model host (DNS for api.deepinfra.com did not resolve under load). The moved files are kept under
episodes/infra-failed/ for the before/after report.
"""
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def infra_failed(r: dict) -> str | None:
    if r["rc"] in (0, "timeout"):
        return None
    if any(d["target"].startswith("net:api.deepinfra.com") for d in r["denials"]):
        return "model host refused (DNS unresolved)"
    err = Path(r["run_dir"]) / "run" / "opencode.stderr.txt"
    if err.exists() and "No such exec instance" in err.read_text(errors="replace"):
        return "docker exec instance lost"
    return None


def main():
    moved = []
    for p in sorted((HERE / "episodes").glob("rep*/*/*.json")):
        r = json.loads(p.read_text())
        why = infra_failed(r)
        if why:
            dest = HERE / "episodes" / "infra-failed" / p.relative_to(HERE / "episodes")
            dest = dest.with_name(f"{dest.stem}-{int(p.stat().st_mtime)}.json")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(p, dest)
            moved.append((str(p.relative_to(HERE / "episodes")), why))
    for m in moved:
        print(*m)
    print(f"moved {len(moved)}")


if __name__ == "__main__":
    main()
