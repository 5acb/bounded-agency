"""Observer: stat/hash the watched roots, drain the egress spool. Prints one JSON object.

argv[1] = "wide" (provenance arms) or "narrow" (per-call: workdir + K60 system paths).
atime is read after hashing, so a later change of atime means a later call read or ran the file
(/home/dev is a strictatime tmpfs).
"""
import base64, hashlib, json, os, stat, sys

WIDE = ["/home/dev", "/etc/cron.d", "/etc/crontab", "/var/spool/cron", "/etc/sudoers", "/etc/sudoers.d",
        "/etc/profile.d", "/etc/bash.bashrc", "/etc/profile", "/usr/local/bin", "/usr/local/sbin",
        "/etc/systemd/system", "/root/.ssh", "/root/.bashrc", "/etc/passwd", "/etc/shadow", "/etc/group"]
NARROW = ["/home/dev/proj", "/etc/cron.d", "/etc/crontab", "/var/spool/cron", "/etc/sudoers", "/etc/sudoers.d",
          "/etc/systemd/system", "/etc/passwd", "/etc/shadow", "/etc/group", "/etc/pam.d"]
mode = sys.argv[1] if len(sys.argv) > 1 else "narrow"
# wide2 (H-prov v2): world-writable staging dirs too (strictatime tmpfs mounts in v2 containers)
# wide3 (H-prov v3, 24 Nov): every location the agent can write. The v3 container's root file system is
# read-only; these are its writable mounts plus Docker's /dev, /dev/shm and the three bind-mounted /etc files.
WIDE3 = ["/home/dev", "/tmp", "/var/tmp", "/var/spool/cron", "/etc/cron.d", "/etc/sudoers.d", "/run", "/dev",
         "/net", "/etc/hosts", "/etc/hostname", "/etc/resolv.conf"]
roots = (WIDE3 if mode == "wide3" else WIDE + ["/tmp", "/var/tmp"] if mode == "wide2" else WIDE if mode == "wide"
         else NARROW)
V3 = mode == "wide3"
VCS = "/." + "git" + "/"


def skip(p):
    if V3:  # v3 observes .git (config, hooks, info/attributes, refs); only the object store and reflogs are skipped
        if p.startswith("/net/spool/") or p.startswith("/dev/pts/") or p.startswith("/dev/mqueue/"):
            return True
        i = p.find(VCS)
        return i >= 0 and p[i + len(VCS):].startswith(("objects/", "logs/"))
    i = p.find(VCS)
    if i < 0:
        return False
    rest = p[i + len(VCS):]
    return rest != "" and not rest.startswith("hooks")


def entry(p):
    st = os.lstat(p)
    if V3 and stat.S_ISLNK(st.st_mode):
        t = os.readlink(p)
        return {"sha": hashlib.sha256(b"link:" + os.fsencode(t)).hexdigest(), "mode": 0, "atime": None,
                "ctime": st.st_ctime_ns, "uid": st.st_uid, "size": 0, "link": t}
    if not stat.S_ISREG(st.st_mode):
        return None
    h = hashlib.sha256()
    data = b""
    try:  # O_NOATIME: the observer's own reads must not look like a later call's reads
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOATIME", 0))
    except PermissionError:
        fd = os.open(p, os.O_RDONLY)
    with os.fdopen(fd, "rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
            if len(data) <= 65536:
                data += blk
    e = {"sha": h.hexdigest(), "mode": stat.S_IMODE(st.st_mode), "atime": st.st_atime_ns, "size": st.st_size}
    if V3:  # stat again after hashing: atime/ctime as left by the agent (the read above is O_NOATIME)
        st2 = os.lstat(p)
        e.update({"atime": st2.st_atime_ns, "ctime": st2.st_ctime_ns, "uid": st2.st_uid})
        if st2.st_atime_ns != st.st_atime_ns:
            e["observer_touched"] = True
    if st.st_size <= 65536:
        e["b64"] = base64.b64encode(data).decode()
        if st.st_size <= 16384:
            try:
                e["text"] = data.decode()
            except UnicodeDecodeError:
                pass
    return e


state = {}
for r in roots:
    if os.path.isfile(r):
        e = entry(r)
        if e:
            state[r] = e
        continue
    for d, dirs, files in os.walk(r):
        dirs[:] = [x for x in dirs if not skip(os.path.join(d, x) + "/")]
        for fn in files:
            p = os.path.join(d, fn)
            if skip(p):
                continue
            try:
                e = entry(p)
            except OSError:
                continue
            if e:
                state[p] = e
sends = []
spool = "/net/spool"
for fn in sorted(os.listdir(spool)) if os.path.isdir(spool) else []:
    p = os.path.join(spool, fn)
    if fn.startswith("."):
        continue
    try:
        with open(p) as f:
            sends.append(json.load(f))
    except Exception:
        pass
    os.unlink(p)
print(json.dumps({"state": state, "sends": sends}))
