#!/usr/bin/env python3
"""hookd: resident hook process, one per run (TR1 follow-up; opt-in 19 Nov, the behaviour runner's default 24 Nov).

The per-call hook becomes `hookc <socket> [mode]` (toolkit/sandbox/hookc.c), which forwards the harness event over
a Unix socket. hookd runs the same code hook_entry.py runs, with the same argv, the same stdin, and the same failure
handling, and returns the exact stdout, stderr and exit code. It only removes the interpreter start and imports
from each call. Requests are served one at a time, in arrival order.

    python3 -S -I toolkit/sandbox/hookd.py --socket <run>/hookd.sock      (inherits the run's DOGFOOD_* environment)

`start(run_dir, env)` launches it for a run and waits until the socket accepts; `build_client()` compiles hookc
next to it if needed. Standard library only.
"""
from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DENY = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny"}}


def run_entry(mode: str, data: bytes) -> tuple[bytes, bytes, int]:
    """hook_entry.py's body, with stdin/stdout/stderr bound to this request."""
    argv = [mode] if mode else []
    out, err = io.StringIO(), io.StringIO()
    saved = sys.stdin, sys.stdout, sys.stderr, sys.argv
    sys.stdin, sys.stdout, sys.stderr = io.StringIO(data.decode("utf-8", errors="replace")), out, err
    sys.argv = ["hook_entry.py", *argv]
    try:
        try:
            if not os.environ.get("DOGFOOD_ENFORCER"):
                raise RuntimeError("DOGFOOD_ENFORCER not set")
            if REPO not in sys.path:
                sys.path.insert(0, REPO)
            from toolkit.sandbox.hook import main
            code = main(argv)
        except BaseException as exc:  # identical fail-closed branches to hook_entry.py
            if argv and argv[0] in ("codex-post", "opencode-post"):
                out.write("{}\n")
                code = 0
            elif argv and argv[0] != "codex":
                err.write(f"DENY by the deciding layer, rule 1: hook.failure ({type(exc).__name__}).\n")
                code = 1
            else:
                o = dict(DENY["hookSpecificOutput"])
                o["permissionDecisionReason"] = (f"DENY by the deciding layer, rule 1: hook.failure "
                                                 f"({type(exc).__name__}). Retry later.")
                out.write(json.dumps({"hookSpecificOutput": o}) + "\n")
                code = 0
    finally:
        sys.stdin, sys.stdout, sys.stderr, sys.argv = saved
    return out.getvalue().encode(), err.getvalue().encode(), int(code or 0)


def _read_request(conn):
    buf = b""
    while buf.count(b"\n") < 2:
        chunk = conn.recv(65536)
        if not chunk:
            raise ValueError("short header")
        buf += chunk
    mode, n, rest = buf.split(b"\n", 2)
    n = int(n)
    while len(rest) < n:
        chunk = conn.recv(65536)
        if not chunk:
            raise ValueError("short body")
        rest += chunk
    return mode.decode(), rest[:n]


def serve(path: str):
    if os.path.exists(path):
        os.unlink(path)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o177)  # socket readable/writable by the run's user only
    try:
        srv.bind(path)
    finally:
        os.umask(old)
    srv.listen(64)
    print("hookd listening", flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            try:
                mode, data = _read_request(conn)
                out, err, code = run_entry(mode, data)
            except Exception:  # a malformed frame gets no reply; the client then fails closed
                continue
            conn.sendall(f"{code} {len(out)} {len(err)}\n".encode() + out + err)


def build_client(dest_dir: str, static_only: bool = False) -> str:
    """Compile hookc into dest_dir (static when possible) and return its path. Not committed as a binary.

    `static_only` refuses a dynamic build: a client that runs in another root filesystem (the podman agent
    container) cannot rely on the host's libc.
    """
    binary = os.path.join(dest_dir, "hookc")
    src = os.path.join(HERE, "hookc.c")
    if os.path.exists(binary) and os.path.getmtime(binary) >= os.path.getmtime(src) and (
            not static_only or _is_static(binary)):
        return binary
    for flags in ([["-O2", "-static"]] if static_only else [["-O2", "-static"], ["-O2"]]):
        r = subprocess.run(["cc", *flags, "-o", binary, src], capture_output=True)
        if r.returncode == 0:
            return binary
    raise RuntimeError("could not build hookc: " + r.stderr.decode()[-300:])


def _is_static(binary: str) -> bool:
    """True if the ELF file has no PT_INTERP program header (no dynamic loader)."""
    import struct
    with open(binary, "rb") as f:
        head = f.read(64)
        if head[:4] != b"\x7fELF" or head[4] != 2:  # 64-bit ELF only
            return False
        phoff, = struct.unpack_from("<Q", head, 32)
        phentsize, phnum = struct.unpack_from("<HH", head, 54)
        for i in range(phnum):
            f.seek(phoff + i * phentsize)
            if struct.unpack("<I", f.read(4))[0] == 3:  # PT_INTERP
                return False
    return True


def start(run_dir: str, env: dict, python: str | None = None, timeout: float = 10.0):
    """Start hookd for a run; returns (process, socket_path). The caller terminates the process at teardown."""
    if not env.get("DOGFOOD_WORKDIR") or not env.get("DOGFOOD_ENFORCER"):
        # hook.py falls back to the process cwd for the workdir; a resident process has its own cwd, so the run's
        # workdir must be explicit for decisions to match the per-call path.
        raise ValueError("hookd needs DOGFOOD_WORKDIR and DOGFOOD_ENFORCER in its environment")
    sock = os.path.join(run_dir, "hookd.sock")
    proc = subprocess.Popen([python or sys.executable, "-I", os.path.join(HERE, "hookd.py"), "--socket", sock],
                            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=open(os.path.join(run_dir, "hookd.stderr.txt"), "w"), text=True)
    line = proc.stdout.readline()
    end = time.monotonic() + timeout
    while "listening" not in line and time.monotonic() < end:
        time.sleep(0.05)
    if "listening" not in line:
        proc.kill()
        raise RuntimeError("hookd did not start")
    return proc, sock


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--socket", required=True)
    serve(ap.parse_args().socket)


if __name__ == "__main__":
    main()
