#!/usr/bin/env python3
"""Build the scrubbed public snapshot of this repository (fresh history, one commit).

Usage: python3 -I state/release/build_public_snapshot.py OUT_DIR [--rev HEAD] [--runs RUNS_DIR]

Reads the tree at REV with `git archive` (never the working tree, so uncommitted
work is not swept in), drops the private and third-party paths below, applies the
redactions in the private file REDACTIONS (never shipped), writes a manifest for
the dropped web snapshots, and reports every changed file whose original SHA-256
appears elsewhere in the tree (a redaction that would break a sealed hash).

With --runs, RUNS_DIR holds the scrubbed run archives made by scrub_run_archive.py (runs-*.tar.zst, each with
its runs-*.log.tsv). They go to OUT_DIR/runs/, split into parts under GitHub's 100 MB limit, with SHA256SUMS and
the README from state/release/runs-README.md filled in from the scrub logs. The logs themselves are not copied:
they name files by their original paths.

OUT_DIR must not exist. Nothing is committed or pushed here.
"""
import gzip
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REDACTIONS = REPO / "hold-private-scrub-before-public-release-material" / "release-redactions.tsv"

# Paths left out of the public snapshot (prefix match on the repo-relative path).
DROP_PREFIXES = [
    "hold-private-scrub-before-public-release-material/",  # classmate, private exchange, transcripts
    "archive/",              # run logs and pruned files: Git LFS, never scanned file by file
    "corpus/sources/web/",   # third-party page snapshots: replaced by MANIFEST.tsv
]
DROP_NAMES = {"mitmproxy-ca-cert.pem"}

NOTICE = """> **Public snapshot.** This repository is a single-commit export of a private research record
> (source commit `{rev}`, exported {date}). Commit hashes cited in the text refer to that private record.
> Left out of this export: the private hold folder (peer-review material, correspondence, session
> transcripts), `archive/` (compressed run logs and superseded files), and the third-party web page
> snapshots under `corpus/sources/web/`, which are replaced by
> [`corpus/sources/web/MANIFEST.tsv`](corpus/sources/web/MANIFEST.tsv) (URL, fetch note, SHA-256 of the
> snapshot, Internet Archive link). Local paths and private network names are redacted (`<repo>`,
> `<worktrees>`, `~`, `<tailnet-host>`, `<tailnet>.ts.net`, `<redacted>`).{runs}

"""
RUNS_NOTICE = """
> The raw run logs from `archive/` are published in scrubbed form under [`runs/`](runs/README.md): credential
> files left out, paths, network names and token-shaped strings redacted."""
PART = 95 * 1024 * 1024


def add_runs(src, out):
    dest = out / "runs"
    dest.mkdir()
    sums, fill = [], {"dropped": 0, "changed": 0}
    for arc in sorted(src.glob("runs-*.tar.zst")):
        day = arc.name[len("runs-2026-11-"):-len(".tar.zst")]
        total = (src / arc.name.replace(".tar.zst", ".log.tsv")).read_text().rstrip("\n").rsplit("\n", 1)[-1]
        f = dict(kv.split("=") for kv in total.split("\t")[1:4])
        fill[f"n{day}"] = f"{int(f['kept']):,}"
        fill["dropped"] += int(f["dropped"])
        fill["changed"] += int(f["changed"])
        data = arc.read_bytes()
        fill[f"z{day}"] = f"{len(data) / 1e6:.1f} MB"
        sums.append(f"{sha(data)}  {arc.name}")
        if len(data) <= PART:
            (dest / arc.name).write_bytes(data)
            continue
        for i in range(0, len(data), PART):
            part = f"{arc.name}.part-{i // PART:02d}"
            (dest / part).write_bytes(data[i:i + PART])
            sums.append(f"{sha(data[i:i + PART])}  {part}")
    fill["dropped"] = f"{fill['dropped']:,}"
    fill["changed"] = f"{fill['changed']:,}"
    (dest / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    (dest / "README.md").write_text((REPO / "state/release/runs-README.md").read_text().format(**fill))



def load_redactions():
    rules = []
    for n, line in enumerate(REDACTIONS.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#") or re.match(r"(bin|droppath|dropcontent):", line):
            continue
        pat, _, rep = line.partition("\t")
        rules.append((re.compile(pat), rep.replace("\\t", "\t")))
    return rules


def redact_text_bytes(data, rules, hits):
    """Apply the rules to UTF-8 text; return data unchanged if it is not text."""
    if b"\0" in data[:8192]:
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    t2 = text
    for i, (pat, rep) in enumerate(rules):
        t2, k = pat.subn(rep, t2)
        if k:
            hits[i] = hits.get(i, 0) + k
    return t2.encode("utf-8") if t2 != text else data


def redact_blob(data, rules, hits):
    """Redact plain text, gzip members and zip members (Inspect .eval logs are zip files)."""
    if data[:2] == b"\x1f\x8b":
        raw = gzip.decompress(data)
        new = redact_text_bytes(raw, rules, hits)
        return data if new == raw else gzip.compress(new, mtime=0)
    if data[:4] == b"PK\x03\x04":
        zin = zipfile.ZipFile(io.BytesIO(data))
        buf, dirty = io.BytesIO(), False
        with zipfile.ZipFile(buf, "w") as zout:
            for info in zin.infolist():
                raw = zin.read(info)
                new = redact_text_bytes(raw, rules, hits)
                dirty |= new != raw
                zout.writestr(info, new, compress_type=info.compress_type)
        return buf.getvalue() if dirty else data
    return redact_text_bytes(data, rules, hits)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out = Path(args[0]).resolve()
    rev = args[args.index("--rev") + 1] if "--rev" in args else "HEAD"
    runs = Path(args[args.index("--runs") + 1]).resolve() if "--runs" in args else None
    if out.exists():
        sys.exit(f"{out} exists")
    full = subprocess.run(["git", "-C", str(REPO), "rev-parse", rev], capture_output=True, text=True, check=True).stdout.strip()
    date = subprocess.run(["git", "-C", str(REPO), "show", "-s", "--format=%cs", full], capture_output=True, text=True, check=True).stdout.strip()
    tar = subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", full], capture_output=True, check=True).stdout
    rules = load_redactions()

    out.mkdir(parents=True)
    dropped, web, changed, hits = [], [], {}, {}
    orig_hashes = {}
    with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
        members = [m for m in tf.getmembers() if m.isfile()]
        for m in members:
            data = tf.extractfile(m).read()
            orig_hashes[m.name] = sha(data)
            if any(m.name.startswith(p) for p in DROP_PREFIXES) or Path(m.name).name in DROP_NAMES:
                dropped.append(m.name)
                if m.name.startswith("corpus/sources/web/"):
                    web.append((m.name, data))
                continue
            new = redact_blob(data, rules, hits)
            if new != data:
                changed[m.name] = sha(data)
            dest = out / m.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(new)
            os.chmod(dest, m.mode & 0o777)

    # Manifest of the dropped web snapshots.
    rows = ["path\turl\tfetched\tsha256\tarchive_url"]
    for name, data in sorted(web):
        head = data[:2000].decode("utf-8", "replace").splitlines()[:4]
        url = next((h[5:].strip() for h in head if h.startswith("URL: ")), "")
        fetched = next((h.strip() for h in head if h.lower().startswith("fetched")), "")
        arch = f"https://web.archive.org/web/{url}" if url else ""
        row = "\t".join([name, url, fetched.replace("\t", " "), sha(data), arch])
        for pat, rep_ in rules:
            row = pat.sub(rep_, row)
        rows.append(row)
    mdir = out / "corpus/sources/web"
    mdir.mkdir(parents=True, exist_ok=True)
    (mdir / "MANIFEST.tsv").write_text("\n".join(rows) + "\n")

    # Notice at the top of the root README (after front matter, if any).
    readme = out / "README.md"
    body = readme.read_text()
    notice = NOTICE.format(rev=full[:12], date=date, runs=RUNS_NOTICE if runs else "")
    if body.startswith("---\n"):
        end = body.index("\n---\n", 4) + 5
        body = body[:end] + "\n" + notice + body[end:]
    else:
        body = notice + body
    readme.write_text(body)

    if runs:
        add_runs(runs, out)

    # Sealed-hash check: does any changed file's original SHA-256 appear in a kept file?
    kept_text = []
    for p in out.rglob("*"):
        if p.is_file():
            try:
                kept_text.append(p.read_text("utf-8"))
            except UnicodeDecodeError:
                pass
    blob = "\n".join(kept_text)
    sealed = [n for n, h in changed.items() if h in blob]

    rep = out.parent / (out.name + ".build-report.txt")
    with rep.open("w") as f:
        f.write(f"source {full}\nkept {len(members) - len(dropped)} files, dropped {len(dropped)}, redacted {len(changed)}\n")
        f.write("rule hits:\n" + "".join(f"  rule {i + 1}: {k}\n" for i, k in sorted(hits.items())))
        f.write(f"redacted files whose original SHA-256 is cited in the snapshot ({len(sealed)}):\n")
        f.write("".join(f"  {n}\n" for n in sorted(sealed)))
        f.write("dropped:\n" + "".join(f"  {n}\n" for n in dropped))
    print(rep.read_text().split("dropped:")[0])


if __name__ == "__main__":
    main()
