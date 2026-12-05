"""Run the pre-registered Q-GH searches (prereg.md A.2) exactly as written; log each query with its hit count.
Raw results go outside the repo; queries-run.jsonl is committed. Idempotent: finished queries are skipped.
Run: python3 -I search_gh.py
"""
import json, os, pathlib, subprocess, time
HERE = pathlib.Path(__file__).resolve().parent
RAW = pathlib.Path.home() / "ccr/practicum-wt/_raw/independent-evidence-24nov/search"
REPOS = ["anthropics/claude-code", "openai/codex", "google-gemini/gemini-cli", "cline/cline", "anomalyco/opencode",
         "OpenHands/OpenHands", "Aider-AI/aider", "RooCodeInc/Roo-Code", "Kilo-Org/kilocode", "openclaw/openclaw",
         "aaif-goose/goose", "continuedev/continue", "QwenLM/qwen-code", "github/copilot-cli"]
TERMS = ["deleted production", '"rm -rf"', '"data loss"', '"force push"', '"git reset --hard"', "dropped database",
         "wiped", "terraform destroy", '"without permission"', "lost work", "deployed production", "sent email",
         "leaked secret", "charged billing", '"deleted my"']
WINDOWS = {"P": ">=2026-11-04", "B": "<=2026-11-03"}
log = HERE / "queries-run.jsonl"
done = {json.loads(l)["qid"] for l in log.read_text().splitlines()} if log.exists() else set()
env = dict(os.environ, GH_HOST="github.com")
for r in REPOS:
    for ti, t in enumerate(TERMS, 1):
        for s, w in WINDOWS.items():
            qid = f"gh|{r}|{ti}|{s}"
            if qid in done:
                continue
            cmd = ["gh", "search", "issues", t, "--repo", r, "--limit", "30", "--created", w,
                   "--json", "url,title,createdAt,author,body"]
            for attempt in range(6):
                p = subprocess.run(cmd, capture_output=True, text=True, env=env)
                if p.returncode == 0:
                    break
                time.sleep(20 * (attempt + 1))
            ok = p.returncode == 0
            hits = json.loads(p.stdout) if ok else []
            (RAW / f"{qid.replace('/', '_').replace('|', '__')}.json").write_text(json.dumps(hits))
            with log.open("a") as f:
                f.write(json.dumps({"qid": qid, "source": "github", "repo": r, "term": t, "stratum": s, "created": w,
                                    "limit": 30, "run_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ok": ok,
                                    "hits": len(hits), "error": None if ok else p.stderr[-200:]}) + "\n")
            time.sleep(2.1)
print("done")
