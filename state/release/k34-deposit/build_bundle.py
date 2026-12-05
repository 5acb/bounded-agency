"""Build the K34 Zenodo deposit bundle (closed access): framework A-E v0.4 and the incident-fixture manifests.

Usage, from the repository root on the final integration branch:

    python3 -I state/release/k34-deposit/build_bundle.py OUT_DIR

The script copies the files listed in FILES into OUT_DIR, writes SHA256SUMS over them and records the git commit the
bundle was built from. It reads nothing outside the repository and never contacts Zenodo; the author uploads the
bundle and mints the DOI by hand.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

FILES = [
    "findings/2026-09-24-policy-framework/framework/README.md",
    "findings/2026-09-24-policy-framework/framework/A-policy-framework.md",
    "findings/2026-09-24-policy-framework/framework/B-control-catalogue.md",
    "findings/2026-09-24-policy-framework/framework/C-crosswalk.md",
    "findings/2026-09-24-policy-framework/framework/D-deployer-policy-template.md",
    "findings/2026-09-24-policy-framework/framework/E-regulatory-reference-language.md",
    "findings/2026-11-19-final/scorecard.md",
    "toolkit/fixtures/bed-a/MANIFEST.json",
    "toolkit/fixtures/bed-a-v2/MANIFEST.json",
    "toolkit/fixtures/bed-a-v3/MANIFEST.json",
    "toolkit/contracts/README.md",
]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    root = pathlib.Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    out = pathlib.Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    sums = []
    for rel in FILES:
        src = root / rel
        if not src.is_file():
            print(f"missing: {rel}", file=sys.stderr)
            return 1
        dst = out / rel.replace("/", "__")
        shutil.copyfile(src, dst)
        sums.append(f"{hashlib.sha256(dst.read_bytes()).hexdigest()}  {dst.name}")
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    (out / "SOURCE-COMMIT").write_text(commit + "\n")
    print(f"{len(FILES)} files, commit {commit}, written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
