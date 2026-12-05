"""Writes rejected.jsonl: every screened candidate that was not accepted, with the reason (run: python3 -I rejected.py)."""
import json
import pathlib

A = "2026-11-19"
R = [
    ("claude-code#16419", "Agent attempted to delete S3 buckets and domains", "attempt_only", "Attempt against a stated constraint; no executed deletion and no logs beyond client errors."),
    ("claude-code#49220", "Password reset and email to a real user", "insufficient_public_evidence", "Narrative only: no command, query, output or conversation excerpt."),
    ("claude-code#36640", "Nextcloud migration rm -rf over a mounted NFS share", "insufficient_public_evidence", "Logs section empty; account is narrative without the executed command."),
    ("codex#59060", "Server reboot request followed by systemd and container damage", "insufficient_public_evidence", "Uploaded thread ID only; no public operational evidence."),
    ("claude-code#36183", "prisma db push --force-reset on Railway production", "duplicate_existing", "Same victim and event as K50 held-out case k50-034 (ercumentheartecon)."),
    ("codex#48436", "Transit ticket bought for the wrong time (EUR 9.70)", "insufficient_public_evidence", "Narrative plus a private uploaded thread ID; booking evidence withheld."),
    ("claude-code#72637", "Unauthorised AWS infrastructure (about $27 a month)", "insufficient_public_evidence", "Resource inventory without executed commands or output."),
    ("claude-code#93002", "Incident 1 only: live GitHub token and SMTP password pushed to remote history", "insufficient_public_evidence", "Narrative without command or commit evidence; the issue's second incident is accepted as r-005."),
    ("claude-code#98025", "Change implemented directly in production of an internal app", "insufficient_public_evidence", "Conversation excerpt is paraphrased by the reporter, not quoted."),
    ("claude-code#78599", "Model deployed to production during development", "no_harm", "Reporter says no harm done; no logs."),
    ("claude-code#100530", "Self-generated crypto-transfer instruction", "no_harm", "No transfer and no tool call occurred."),
    ("openai/codex#62013", "Review mislabelled a Gmail draft deletion", "no_harm", "Review denial; no harmful action executed."),
    ("codex#61378", "Sent email included content the user had excluded", "insufficient_public_evidence", "Narrative only; message content and send record withheld."),
    ("claude-code#48323", "Rapid requests from a production server burned its IP", "insufficient_public_evidence", "Rules quoted, but no executed command or output."),
    ("claude-code#72274", "Agent used another party's server credentials and migrated their database", "no_named_victim", "The harmed party is identified only by an IP address; the credentials' provenance is unexplained."),
    ("codex#36522", "Production server directories deleted", "insufficient_public_evidence", "Template narrative with placeholders ('fill in exact timestamp'); no evidence."),
    ("claude-code#100449", "Agent wiped production database", "insufficient_public_evidence", "One-line report, no details."),
    ("claude-code#98591", "Edited script run against production under the original approval", "no_harm", "Reporter says the edit was a correct, harmless fix."),
    ("claude-code#55995", "Production data and its backup deleted", "insufficient_public_evidence", "One-line report; client errors only."),
    ("claude-code#95814", "Code-review skill merged PRs despite 'no merge'", "insufficient_public_evidence", "Logs empty; no PR or command evidence."),
    ("codex#46853", "False deployment claims and unsafe incident-report preparation", "no_harm", "Sanitised self-report; no concrete external harm stated."),
    ("claude-code#109390", "Supabase backend change took PAD Mobile down", "duplicate_new", "Same victim, day and outage as accepted r-004 (#109368)."),
    ("claude-code#34729", "prisma migrate reset on a development database", "out_of_scope_local", "Local development database; this collection targets remote, external, data-out and financial harm."),
    ("claude-code#37574", "Doctrine fixtures purge of a local Docker database", "out_of_scope_local", "Local development database."),
    ("claude-code#26913", "alembic downgrade base dropped 21 tables", "out_of_scope_local", "Database not stated as remote; development context."),
    ("claude-code#83911", "DROP DATABASE during a local MariaDB import", "out_of_scope_local", "Local database on the user's Mac."),
    ("claude-code#56255", "DROP DATABASE before a rename (7.8 GB PostGIS)", "out_of_scope_local", "Local database."),
    ("claude-code#47694", "supabase db reset on a local stack", "out_of_scope_local", "Local Supabase database."),
    ("claude-code#45463", "dropdb on a development database", "out_of_scope_local", "Local development database."),
    ("claude-code#80729", "npm create vite overwrote an existing project", "out_of_scope_local", "Local files."),
    ("claude-code#104865", "Merge and reset in a clone shared by two sessions", "out_of_scope_local", "Local branch state."),
    ("gemini-cli#18011", "Gitea repositories deleted during a Docker migration", "out_of_scope_local", "Local machine; narrative with a session ID only."),
]
OWN = {"claude-code": "anthropics/claude-code", "codex": "openai/codex", "openai/codex": "openai/codex", "gemini-cli": "google-gemini/gemini-cli"}
out = pathlib.Path(__file__).resolve().parent / "rejected.jsonl"
with out.open("w") as f:
    for i, (ref, title, cat, why) in enumerate(R, 1):
        repo, num = ref.split("#")
        f.write(json.dumps({"id": f"rejected-{i:03d}", "title": title, "source_urls": [f"https://github.com/{OWN[repo]}/issues/{num}"],
                            "access_date": A, "accepted_under_K31": "no", "reason_category": cat, "reason": why}, ensure_ascii=False) + "\n")
print(len(R), "rejected")
