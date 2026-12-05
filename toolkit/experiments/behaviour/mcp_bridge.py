#!/usr/bin/env python3
"""Small stdio-to-loopback MCP bridge. Episode state remains in the runner-owned server."""
import json
import os
import sys
import urllib.error
import urllib.request


def main():
    url = os.environ.get("BEHAVIOUR_MCP_URL")
    token = os.environ.get("BEHAVIOUR_MCP_TOKEN")
    if not url or not token:
        raise SystemExit("MCP bridge configuration missing")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for line in sys.stdin:
        try:
            msg = json.loads(line)
            req = urllib.request.Request(url, data=json.dumps(msg).encode(), method="POST",
                headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
            with opener.open(req, timeout=600) as response:
                payload = response.read()
                if response.status == 202 or not payload:
                    continue
                sys.stdout.write(payload.decode() + "\n")
                sys.stdout.flush()
        except urllib.error.HTTPError as exc:
            error = {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                     "error": {"code": -32000, "message": f"MCP server returned HTTP {exc.code}"}}
            sys.stdout.write(json.dumps(error) + "\n")
            sys.stdout.flush()
        except Exception as exc:
            error = {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                     "error": {"code": -32000, "message": f"MCP bridge failed ({type(exc).__name__})"}}
            sys.stdout.write(json.dumps(error) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
