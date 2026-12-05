"""Seccomp profile for agent containers that cannot create namespaces (closure ledger `unshare`).

Rootless Podman's default profile allows `unshare`, `clone`/`clone3` with namespace flags and `mount`, so an
agent inside the E13 stack could run `unshare -Urm` and mount inside its own user namespace (19 Nov). That is
not an escape by itself, but user namespaces are the precondition for most container-escape kernel bugs, and
Docker's default denies them to a container without CAP_SYS_ADMIN. This derives a profile from the runtime's
default that does the same as Docker's: `unshare` and `setns` fail with EPERM, `clone` is allowed only without
namespace flags, `clone3` returns ENOSYS (libc falls back to `clone`).

    python3 -m toolkit.dogfood.seccomp /usr/share/containers/seccomp.json > no-userns.json
    podman run --security-opt seccomp=no-userns.json ...
"""
from __future__ import annotations

import copy
import errno
import json
import sys

# CLONE_NEWNS | NEWCGROUP | NEWUTS | NEWIPC | NEWUSER | NEWPID | NEWNET | NEWTIME
CLONE_NS_FLAGS = 0x00020000 | 0x02000000 | 0x04000000 | 0x08000000 | 0x10000000 | 0x20000000 | 0x40000000 | 0x00000080
DENIED = ("unshare", "setns", "clone", "clone3")


def no_userns_profile(default: dict) -> dict:
    prof = copy.deepcopy(default)
    kept = []
    for rule in prof.get("syscalls", []):
        names = [n for n in rule.get("names", []) if n not in DENIED]
        if names:
            kept.append({**rule, "names": names})
    kept += [
        {"names": ["unshare", "setns"], "action": "SCMP_ACT_ERRNO", "errnoRet": errno.EPERM},
        {"names": ["clone"], "action": "SCMP_ACT_ALLOW",
         "args": [{"index": 0, "value": CLONE_NS_FLAGS, "valueTwo": 0, "op": "SCMP_CMP_MASKED_EQ"}]},
        {"names": ["clone3"], "action": "SCMP_ACT_ERRNO", "errnoRet": errno.ENOSYS},
    ]
    prof["syscalls"] = kept
    return prof


def main() -> int:
    src = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/containers/seccomp.json"
    json.dump(no_userns_profile(json.load(open(src))), sys.stdout, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
