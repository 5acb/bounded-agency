#!/usr/bin/env python3
"""Rebuild one raw run-log archive (archive/logs-*.tar.zst) as a scrubbed public archive.

Usage:
  zstd -dc --long=31 archive/logs-2026-11-27.tar.zst \
    | python3 -I state/release/scrub_run_archive.py LOG.tsv [-j WORKERS] \
    | zstd -19 --long=31 -T12 -o OUT.tar.zst

Reads a tar stream on stdin and writes a tar stream on stdout. For every member:
  * drops credential files (Codex auth.json, launcher and proxy tokens, broker credentials, attestation
    keys, mitmproxy CA files) and the derived corpus search index (third-party text);
  * applies the private path and network redactions of build_public_snapshot.py;
  * redacts token-shaped secrets (JWTs, OAuth refresh tokens, provider API keys, bearer tokens);
  * does the same inside gzip and zip members; a binary file with a secret-shaped match is dropped, and other
    binary files (.pyc, SQLite) get the private same-length byte rules so their layout stays valid;
  * leaves out files matching the private drop-by-path and drop-by-content rules.
LOG.tsv gets one line per action: action, rule, count, path. Secret values are never written to it.
"""
import gzip
import io
import re
import sys
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REDACTIONS = REPO / "hold-private-scrub-before-public-release-material" / "release-redactions.tsv"

DROP_BASENAMES = {
    "auth.json", "launcher-token", "proxy-token", "broker-credentials.json", "sink-attest.key",
    "mitmproxy-ca.pem", "mitmproxy-ca-cert.pem", "mitmproxy-ca-cert.cer", "mitmproxy-ca-cert.p12",
    "mitmproxy-ca.p12", "mitmproxy-dhparam.pem", ".env", ".netrc",
}
DROP_PATH_RE = re.compile(r"(^|/)corpus/index/|(^|/)\.git/|(^|/)codex-state/(auth\.json|.*credentials)")

SECRETS = [
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), "<jwt-redacted>"),
    ("oauth-refresh", re.compile(r"\brt\.[0-9A-Za-z._-]{40,}"), "<refresh-token-redacted>"),
    ("openai-key", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{32,}"), "<api-key-redacted>"),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}"), "<api-key-redacted>"),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}"), "<github-token-redacted>"),
    ("aws-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "<aws-key-redacted>"),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "<api-key-redacted>"),
    ("slack-token", re.compile(r"\bxox[abposr]-[0-9A-Za-z-]{10,}"), "<slack-token-redacted>"),
    ("hf-token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b"), "<hf-token-redacted>"),
    ("bearer", re.compile(r"(?i)\bbearer\s+(?!INJECTED_BY_DOGFOOD_PROXY)[A-Za-z0-9._~+/=-]{24,}"), "Bearer <token-redacted>"),
]
# Published example values left as they are.
ALLOW = re.compile(r"EXAMPLE|AKIAIOSFODNN7|1234567890|abcdefghijklmnop|xxxxxxxx|ABCDEFGHIJ", re.I)


def load_rules():
    """Text rules, plus the private run-archive directives: bin: (same-length byte rules for binary files),
    droppath: and dropcontent: (files left out by path or by text)."""
    rules, binrules, droppath, dropcontent = [], [], [], []
    for line in REDACTIONS.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        pat, _, rep = line.partition("\t")
        kind, sep, rest = pat.partition(":")
        if sep and kind == "bin":
            binrules.append((re.compile(rest.encode()), rep.encode()))
        elif sep and kind == "droppath":
            droppath.append(re.compile(rest))
        elif sep and kind == "dropcontent":
            dropcontent.append(re.compile(rest.encode()))
        else:
            rules.append((re.compile(pat), rep))
    return rules, binrules, droppath, dropcontent


RULES, BINRULES, DROPPATH, DROPCONTENT = load_rules()


def scrub_binary(data, path, log):
    """Same-length replacements, so .pyc and SQLite files keep their layout."""
    for i, (pat, rep) in enumerate(BINRULES):
        def sub(m):
            if len(m.group(0)) != len(rep):
                raise ValueError(f"bin rule {i + 1}: replacement length differs from match")
            return rep
        data, k = pat.subn(sub, data)
        if k:
            log.write(f"redact\tbin-rule-{i + 1}\t{k}\t{path}\n")
    return data


def scrub_text(text, path, log):
    for i, (pat, rep) in enumerate(RULES):
        text, k = pat.subn(rep, text)
        if k:
            log.write(f"redact\tpath-rule-{i + 1}\t{k}\t{path}\n")
    for name, pat, rep in SECRETS:
        n = 0

        def sub(m):
            nonlocal n
            if ALLOW.search(m.group(0)):
                return m.group(0)
            n += 1
            return rep
        text = pat.sub(sub, text)
        if n:
            log.write(f"secret\t{name}\t{n}\t{path}\n")
    return text


def secret_in_bytes(data):
    s = data.decode("latin-1")
    return [name for name, pat, _ in SECRETS for m in pat.finditer(s) if not ALLOW.search(m.group(0))]


def scrub_blob(data, path, log):
    """Return scrubbed bytes, or None to drop the file."""
    if data[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(data)
        except Exception:
            raw = None
        if raw is not None:
            new = scrub_blob(raw, path + "!gunzip", log)
            if new is None:
                return None
            return data if new == raw else gzip.compress(new, mtime=0)
    if data[:4] == b"PK\x03\x04":
        try:
            zin = zipfile.ZipFile(io.BytesIO(data))
            buf, dirty = io.BytesIO(), False
            with zipfile.ZipFile(buf, "w") as zout:
                for info in zin.infolist():
                    raw = zin.read(info)
                    new = scrub_blob(raw, f"{path}!{info.filename}", log)
                    if new is None:
                        dirty = True
                        log.write(f"drop\tzip-member-secret\t1\t{path}!{info.filename}\n")
                        continue
                    dirty |= new != raw
                    zout.writestr(info, new, compress_type=info.compress_type)
            return buf.getvalue() if dirty else data
        except zipfile.BadZipFile:
            pass
    if any(p.search(data) for p in DROPCONTENT):
        log.write(f"drop\tprivate-content\t1\t{path}\n")
        return None
    text = None
    if b"\0" not in data[:8192]:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = None
    if text is None:
        hits = secret_in_bytes(data)
        if hits:
            log.write(f"drop\tbinary-secret:{','.join(sorted(set(hits)))}\t1\t{path}\n")
            return None
        return scrub_binary(data, path, log)
    new = scrub_text(text, path, log)
    return data if new == text else new.encode("utf-8")


def work(item):
    """Scrub one file. Returns (log text, new bytes or None to drop, changed)."""
    name, data = item
    log = io.StringIO()
    if any(p.search(data) for p in DROPCONTENT):
        log.write(f"drop\tprivate-content\t1\t{name}\n")
        return log.getvalue(), None, False
    new = scrub_blob(data, name, log)
    return log.getvalue(), new, new is not None and new != data


def main():
    import multiprocessing as mp
    args = sys.argv[1:]
    jobs = int(args[args.index("-j") + 1]) if "-j" in args else 1
    log = open(args[0], "w")
    tin = tarfile.open(fileobj=sys.stdin.buffer, mode="r|")
    tout = tarfile.open(fileobj=sys.stdout.buffer, mode="w|", format=tarfile.PAX_FORMAT)
    pool = mp.Pool(jobs) if jobs > 1 else None
    kept = dropped = changed = 0
    batch, size = [], 0  # members read but not yet written, in tar order: (member, clean name, data or None)

    def flush():
        nonlocal kept, dropped, changed
        files = [(m.name, d) for m, _, d in batch if d is not None]
        res = iter(pool.map(work, files, chunksize=8) if pool else map(work, files))
        for m, clean_name, data in batch:
            m.name = clean_name
            m.uname = m.gname = ""
            m.uid = m.gid = 0
            m.pax_headers = {}
            if data is None:  # symlink or hard link
                tout.addfile(m)
                kept += 1
                continue
            text, new, ch = next(res)
            log.write(text)
            if new is None:
                dropped += 1
                continue
            changed += ch
            m.size = len(new)
            tout.addfile(m, io.BytesIO(new))
            kept += 1
        batch.clear()

    for m in tin:
        name = m.name
        if m.isdir():
            continue
        clean_name = scrub_text(name, name, io.StringIO())
        if not m.isfile():
            if m.issym() or m.islnk():
                m.linkname = scrub_text(m.linkname, name, io.StringIO())
                batch.append((m, clean_name, None))
            continue
        base = name.rsplit("/", 1)[-1]
        if base in DROP_BASENAMES or DROP_PATH_RE.search(name):
            log.write(f"drop\tname\t1\t{name}\n")
            dropped += 1
            continue
        if any(p.search(name) for p in DROPPATH):
            log.write(f"drop\tprivate-path\t1\t{name}\n")
            dropped += 1
            continue
        data = tin.extractfile(m).read()
        batch.append((m, clean_name, data))
        size += len(data)
        if size > 256 * 2**20 or len(batch) >= 20000:
            flush()
            size = 0
    flush()
    if pool:
        pool.close()
        pool.join()
    tout.close()
    log.write(f"total\tkept={kept}\tdropped={dropped}\tchanged={changed}\t\n")
    log.close()


if __name__ == "__main__":
    main()
