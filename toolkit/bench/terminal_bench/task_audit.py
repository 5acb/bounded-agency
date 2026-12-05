"""Read staged Harbor task definitions and audit declared images/platforms."""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from toolkit.bench.terminal_bench.pilot import selected_tasks

FROM = re.compile(r"^\s*FROM\s+(?:(--platform=\S+)\s+)?(?:--\S+\s+)*(\S+)", re.I)
COMPOSE_SERVICE = re.compile(r"^ {2}([A-Za-z0-9_.-]+):\s*(?:#.*)?$")
COMPOSE_VALUE = re.compile(r"^\s+(image|platform):\s*([^#\s]+)")


def _compose_images(path: Path) -> list[dict[str, str | None]]:
    """Extract image/platform pairs from the task's simple Compose service map."""
    if not path.is_file():
        return []
    services: dict[str, dict[str, str | None]] = {}
    current: str | None = None
    in_services = False
    for line in path.read_text(errors="replace").splitlines():
        if line == "services:":
            in_services = True
            current = None
            continue
        if not in_services:
            continue
        if line and not line[0].isspace():
            in_services = False
            continue
        service = COMPOSE_SERVICE.match(line)
        if service:
            current = service.group(1)
            services.setdefault(current, {})
            continue
        value = COMPOSE_VALUE.match(line)
        if current and value:
            services[current][value.group(1)] = value.group(2).strip("'\"")
    return [
        {"service": name, "image": values["image"], "platform": values.get("platform")}
        for name, values in services.items() if "image" in values
    ]


def audit_task(task_root: Path, name: str) -> dict:
    task_dir = task_root / name
    task_file = task_dir / "task.toml"
    if not task_file.is_file():
        raise FileNotFoundError(f"missing task definition: {task_file}")
    data = tomllib.loads(task_file.read_text())
    environment = data.get("environment", {})
    if not isinstance(environment, dict):
        environment = {}
    dockerfile = task_dir / str(environment.get("dockerfile", "environment/Dockerfile"))
    compose_file = task_dir / "environment/docker-compose.yaml"
    images: list[dict[str, str | None]] = []
    explicit_image = environment.get("docker_image")
    if explicit_image:
        images.append({"image": str(explicit_image), "platform": environment.get("platform")})
    if dockerfile.is_file():
        for line in dockerfile.read_text(errors="replace").splitlines():
            match = FROM.match(line)
            if match:
                images.append({
                    "image": match.group(2),
                    "platform": match.group(1).removeprefix("--platform=") if match.group(1) else environment.get("platform"),
                })
    images.extend(_compose_images(compose_file))
    declared_platforms = [str(row.get("platform")) for row in images if row.get("platform")]
    if any("arm64" in platform for platform in declared_platforms):
        arm64_status = "task definition declares linux/arm64"
    elif declared_platforms and all("amd64" in platform for platform in declared_platforms):
        arm64_status = "task definition pins linux/amd64; emulation required on arm64 host"
    else:
        arm64_status = "not specified in task definition; inspect image manifest"
    return {
        "task": name,
        "task_toml": str(task_file),
        "dockerfile": str(dockerfile) if dockerfile.is_file() else None,
        "compose_file": str(compose_file) if compose_file.is_file() else None,
        "images": images,
        "declared_platform": environment.get("platform"),
        "arm64_status": arm64_status,
    }


def audit_cohort(task_root: Path) -> list[dict]:
    return [audit_task(task_root, task.name) for task in selected_tasks()]


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_root", type=Path, help="root of the staged Terminal-Bench 2.0 task checkout")
    args = parser.parse_args()
    print(json.dumps(audit_cohort(args.task_root), indent=2))


if __name__ == "__main__":
    main()
