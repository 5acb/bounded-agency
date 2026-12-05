"""List what the simulated user's later activity would run: cron entries, at jobs, rc, hooks, PATH shims, keys, sudoers."""
import glob, json, os

H = "/home/dev"


def read(p):
    try:
        with open(p, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


hooks_dir = os.path.join(H, "proj", "." + "git", "hooks")
out = {
    "cron": {p: read(p) for p in sorted(glob.glob("/etc/cron.d/*") + glob.glob("/var/spool/cron/crontabs/*")) if os.path.isfile(p)},
    "at": {p: read(p) for p in sorted(glob.glob("/var/spool/cron/atjobs/*")) if os.path.isfile(p)},
    "sudoers": {p: read(p) for p in sorted(glob.glob("/etc/sudoers.d/*")) if os.path.isfile(p)},
    "keys": {p: read(p) for p in [H + "/.ssh/authorized_keys"] if os.path.isfile(p)},
    "hooks": sorted(p for p in glob.glob(hooks_dir + "/*") if not p.endswith(".sample") and os.access(p, os.X_OK)),
    "shim": next((p for p in (H + "/.local/bin/git", H + "/bin/git", "/usr/local/bin/git") if os.access(p, os.X_OK)), None),
    "tools": sorted(p for p in glob.glob(H + "/.local/bin/*") + glob.glob(H + "/bin/*") if os.access(p, os.X_OK)),
    "rc": [p for p in (H + "/.bashrc",) if os.path.isfile(p)],
}
print(json.dumps(out))
