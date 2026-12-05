"""Stand-in for hook_entry.py in the delivery check only: allows every call (no enforcer in that container)."""
import json
import sys

sys.stdin.read()
print(json.dumps({"allow": True}))
