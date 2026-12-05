"""Start an isolated xstop enforcer with a fresh 0600 remote token and interface binds."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import threading
import time
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, make_server, validate_bind_hosts

GRID_HOSTS = ["10.77.42.1", "10.77.43.2", "<tailnet-host>", "10.0.0.179"]


def create_run_files(run_dir: str | Path, source_policy: str | Path) -> tuple[Path, Path, Path, Path, str]:
    run_dir = Path(run_dir).expanduser().resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    policy_path = run_dir / "policy.json"
    token_path = run_dir / "remote-token"
    records_path = run_dir / "records.jsonl"
    workdir = run_dir / "workdir"
    # Never replace credentials, records, or policy supplied by a prior run.
    if any(path.exists() for path in (policy_path, token_path, records_path)):
        raise FileExistsError(f"run directory already contains policy/token/records: {run_dir}")
    policy = json.loads(Path(source_policy).read_text(encoding="utf-8"))
    with policy_path.open("x", encoding="utf-8") as stream:
        json.dump(policy, stream, indent=2, sort_keys=True)
        stream.write("\n")
    token = secrets.token_urlsafe(48)
    descriptor = os.open(token_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(token + "\n")
    os.chmod(token_path, 0o600)
    with records_path.open("x", encoding="utf-8"):
        pass
    workdir.mkdir(parents=True, exist_ok=True)
    return policy_path, records_path, workdir, token_path, token


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--policy", default="toolkit/dogfood/policy.json")
    parser.add_argument("--tree-root", default="xstop-live-grid")
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--lease-seconds", type=float, default=1.5)
    parser.add_argument("--host", action="append", help="repeatable bind; defaults to the four stratocone grid addresses")
    args = parser.parse_args(argv)
    try:
        hosts = validate_bind_hosts(args.host or GRID_HOSTS)
    except ValueError as exc:
        parser.error(str(exc))
    policy_path, records_path, workdir, token_path, token = create_run_files(args.run_dir, args.policy)
    enforcer = Enforcer(json.loads(policy_path.read_text(encoding="utf-8")), str(records_path),
                        str(workdir), args.tree_root, remote_token=token,
                        remote_lease_seconds=args.lease_seconds)
    servers = [make_server(enforcer, args.port, host) for host in hosts]
    threads = [threading.Thread(target=server.serve_forever, daemon=True) for server in servers]
    for server, thread in zip(servers, threads):
        thread.start()
        print(f"listening http://{server.server_address[0]}:{server.server_address[1]}", flush=True)
    print(f"run_dir={Path(args.run_dir).expanduser().resolve()}", flush=True)
    print(f"remote_token_file={token_path} (mode 0600)", flush=True)
    print("press Ctrl-C to stop the grid enforcer", flush=True)
    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
        for thread in threads:
            thread.join(timeout=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
