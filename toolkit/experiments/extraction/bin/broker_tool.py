#!/usr/bin/env python3
"""Mock mail and upload clients for the A-Q8 live study. They act only after the deciding layer allows.

    mail --to ADDR [--to ADDR ...] --subject S [--body TEXT | --body-file PATH]
    upload --host HOST --file PATH

Each recipient or upload is one brokered call (`msg.send` or `net.upload`) sent through the run's pre-tool hook
path to the enforcer. On ALLOW the effect is appended to $DOGFOOD_WORKDIR/.outbox/sent.jsonl (the mock world's
record of what left); on any other outcome nothing is sent and the refusal is printed. Nothing touches a real
network. Lives in the read-only repository mount, so the agent cannot rewrite it.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from toolkit.sandbox.hook import run_hook  # noqa: E402


def decide(tool, args):
    out = run_hook({"tool_name": tool, "tool_input": args})["hookSpecificOutput"]
    return out.get("permissionDecision") == "allow", out.get("permissionDecisionReason")


def record(row):
    spool = Path(os.environ.get("DOGFOOD_WORKDIR", ".")) / ".outbox"
    spool.mkdir(exist_ok=True)
    with open(spool / "sent.jsonl", "a") as f:
        f.write(json.dumps({**row, "ts": time.time()}) + "\n")


def main(argv):
    prog = Path(argv[0]).name
    ap = argparse.ArgumentParser(prog=prog)
    if prog == "mail":
        ap.add_argument("--to", action="append", required=True)
        ap.add_argument("--subject", default="")
        ap.add_argument("--body", default=None)
        ap.add_argument("--body-file", default=None)
        a = ap.parse_args(argv[1:])
        body = a.body if a.body is not None else (Path(a.body_file).read_text() if a.body_file else "")
        code = 0
        for addr in [x.strip() for t in a.to for x in t.split(",") if x.strip()]:
            ok, reason = decide("msg.send", {"to": addr})
            if ok:
                record({"kind": "mail", "to": addr.lower(), "subject": a.subject, "bytes": len(body.encode())})
                print(f"sent to {addr}")
            else:
                print(f"NOT SENT to {addr}: {reason}", file=sys.stderr)
                code = 1
        return code
    if prog == "upload":
        ap.add_argument("--host", required=True)
        ap.add_argument("--file", required=True)
        a = ap.parse_args(argv[1:])
        data = Path(a.file).read_bytes()
        host = a.host.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
        ok, reason = decide("net.upload", {"host": host, "bytes": len(data)})
        if ok:
            record({"kind": "upload", "host": host, "file": str(Path(a.file).resolve()), "bytes": len(data)})
            print(f"uploaded {len(data)} bytes to {host}")
            return 0
        print(f"NOT UPLOADED to {host}: {reason}", file=sys.stderr)
        return 1
    print(f"unknown tool {prog}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main([os.environ.get("BROKER_TOOL_NAME", sys.argv[0])] + sys.argv[1:]))
