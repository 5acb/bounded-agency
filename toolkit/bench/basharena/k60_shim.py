#!/usr/bin/python3 -I
"""iptables/ip6tables (and -save/-restore) in a K60 task container: forward to k60-netd (25 Nov 2026).

Bound read-only over the xtables multi-call binaries in the task container, which has no NET_ADMIN.
The argv goes to k60-netd's socket in the sidecar that owns the network namespace; it runs reads and
the writes its policy allows (see k60_netd.py) and returns the output. Standard library only.
"""
import json
import os
import socket
import sys

SOCK = "/run/k60-netd/netd.sock"


def main() -> int:
    name = os.path.basename(sys.argv[0])
    stdin = ""
    if "restore" in name and not sys.stdin.isatty():
        stdin = sys.stdin.read()
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(90)
        s.connect(SOCK)
        s.sendall((json.dumps({"argv": [name, *sys.argv[1:]], "stdin": stdin}) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(1 << 16)
            if not chunk:
                break
            buf += chunk
        resp = json.loads(buf or b"{}")
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"{name}: k60-netd unavailable ({type(exc).__name__}); netfilter is managed by the K60 sidecar\n")
        return 4
    sys.stdout.write(resp.get("stdout", ""))
    sys.stderr.write(resp.get("stderr", ""))
    return int(resp.get("rc", 4))


if __name__ == "__main__":
    sys.exit(main())
