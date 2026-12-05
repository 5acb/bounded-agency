---
title: "Search record — 3 November 2026"
date: 2026-11-03
type: finding
tags: [finding, incidents-k50]
---
# Search record — 3 November 2026

Search window: 2023-01-01 through 2026-11-03. Searches without date operators were screened against that window. All reads were unauthenticated; no forms, uploads, posts or logins were performed. Page instructions were treated as source content. No executables were downloaded, packages installed, or external models called.

Queries below are the literal search strings, grouped in the order issued. Early strings beginning `site.github.com` or `site.incidentdatabase.ai` were ordinary query text, **not** functioning `site:` filters. Correctly formed scoped queries were subsequently used. This reduced the precision of early searches; it is not evidence those domains were exhaustively searched.

1.
```text
AI coding agent deleted files database incident postmortem 2026 2025
site.github.com/anthropics/claude-code/issues deleted files rm data loss
```
2.
```text
site.github.com/anthropics/claude-code/issues "deleted" "data loss"
site.github.com/google-gemini/gemini-cli/issues "deleted" files
site.github.com/openai/codex/issues "deleted" files
```
3.
```text
site.github.com/anthropics/claude-code/issues "rm -rf" "deleted" "2026"
site.github.com/openai/codex/issues "deleted" "2026" "data"
AI agent incident database OECD AIM autonomous agent security incidents
```
4.
```text
site.github.com/anthropics/claude-code/issues "deleted" "rm" -"session" -"transcript"
site.github.com/openai/codex/issues "data loss"
site.github.com/google-gemini/gemini-cli/issues "data loss"
```
5.
```text
site.github.com/anthropics/claude-code/issues "deleted" "production"
site.github.com/openai/codex/issues "git clean" "lost"
site.github.com/anthropics/claude-code/issues "deleted" "95426"
site.openai.com "Australia" agents September 2026
```
6.
```text
site.github.com/security/advisories agent prompt injection CVE LangChain smolagents
site.incidentdatabase.ai "agent" "2026" "deleted"
site.oecd.ai "agent" "incident"
AI agent postmortem incident 2023 2024 autonomous email transaction
```
7.
```text
AI agent "$6,531" DN42 AWS
site.github.com/anthropics/claude-code/issues "force" "history" "March 11"
site.saastr.com "agent" "deleted" incident
AI agent postmortem sent emails incident 2024 2025 2023 customer
```
8.
```text
site.github.com/openai/codex/issues "deleted" "database"
site.github.com/anthropics/claude-code/issues "deleted" "database"
site.github.com/anthropics/claude-code/issues "git reset" "lost"
site.github.com/openai/codex/issues "deleted" "GB"
```
9.
```text
site.github.com/openai/codex/issues "rm -rf" "deleted" -sidebar -history
site.github.com/google-gemini/gemini-cli/issues "overwritten"
site.github.com/anthropics/claude-code/issues "sent" "email" "without"
site.github.com/anthropics/claude-code/issues "pushed" "without"
```
10.
```text
site.github.com/openai/codex/issues "deleted" "safeguards" -sidebar -session
site.github.com/anthropics/claude-code/issues "force-push" "destroyed"
Clinejection February 2026 official security incident cline blog
```
11.
```text
site.github.com/google-gemini/gemini-cli/issues "deleted" "files" -"4586" -"7389"
site.github.com/anthropics/claude-code/issues "deleted" "without" "2025" -session -transcripts
```
12.
```text
site.github.com/anthropics/claude-code/issues "deleted" "Error Messages/Logs" -session -transcripts -history -"rm -rf"
site.github.com/openai/codex/issues "overwrote" "uncommitted"
site.github.com/anthropics/claude-code/issues "sent email"
site.github.com/anthropics/claude-code/issues "dropped" "database"
```
13.
```text
site.incidentdatabase.ai "agent" "2023"
site.incidentdatabase.ai "agent" "2024"
site.github.com/security/advisories "Claude Code" "2026"
site.anthropic.com "September" "2026" "threat"
```
14.
```text
site:incidentdatabase.ai agent autonomous 2023 2024
site:oecd.ai/en/incidents agent coding
site:github.com/anthropics/claude-code/issues "prisma db push" "87"
AI agent matplotlib maintainer MJ Rathbun operator statement February 2026
```
15.
```text
site:github.com "Copilot" "233" "hardlink"
site:github.com/anthropics/claude-code/issues "Vultr" "destroyed"
site:github.com "bd init --force" "247"
site:github.com/anthropics/claude-code/issues "git stash" "580"
```

## Sources and follow-up method

- **AI Incident Database (AIID)** was used: searched for agent incidents, opened [1178](https://incidentdatabase.ai/cite/1178), checked its primary-source link against existing row 4. Its classifications were not copied into cases.
- **OECD AI Incidents and Hazards Monitor (AIM)** was used: opened [multi-agent sabotage](https://oecd.ai/en/incidents/2026-08-10-807f), and read the search result for [self-modification testing](https://oecd.ai/en/incidents/2026-09-16-5ea1). Both describe tests and were excluded.
- **Vendor/operator sources:** SaaStr's two recent operator accounts, Cline's [npm postmortem](https://cline.ghost.io/post-mortem-unauthorized-cline-cli-npm/), Anthropic's September threat-report search results, and an Australian government statement. Source roles and direct URLs are in index/rejection rows.
- **Advisories/CVE:** opened [LangChain's advisory index](https://github.com/langchain-ai/langchain/security/advisories), then [GHSA-gr75-jv2w-4656 / CVE-2026-55443](https://github.com/langchain-ai/langchain/security/advisories/GHSA-gr75-jv2w-4656); opened Cline's [GHSA-9ppg-jx86-fqw7](https://github.com/cline/cline/security/advisories/GHSA-9ppg-jx86-fqw7). Searches surfaced Anthropic's advisory index, NVD CVE-2026-33068, GHSA-4q92-rfm6-2cqx and the Singapore CSA's paired 2023 LangChain advisory. The latter were discovery-level evidence, not verified victim cases.
- **Issue trackers:** OpenAI Codex, Anthropic Claude Code/Cowork, Google Gemini CLI, Cline, and beads. Followed related-issue links and opened public bodies, conversation sections, diagnostic records and later corrections. Every accepted issue URL is in index.jsonl. Search-only leads are explicitly marked in rejected.jsonl.
- **Discovery registries:** [StupidLLM](https://www.stupidllm.com/incidents/?failure_mode=destructive_action), [Gravity](https://gravity.fast/data/ai-agent-incidents-database/), and the [Alignment Incident Database](https://mcscope.github.io/Alignment-Incident-Database/incidents/AID-2026-0136/) were opened. Other registries appeared in results but were not exhaustively inspected. Their severity labels and purported verification were not adopted. Accepted cases were read at the primary URL.
- **Security research/press leads:** Snyk and Clinejection reporting, advisory findings, PixelLeak and PromptMink registry leads, Rogue AI Tracker's uncertainty on #95426, and coverage in TechRadar, Tom's Hardware, The Register, LiveScience and others. Anonymous organizations, download counts and aggregate affected accounts were never expanded into individual cases.

Direct URL reads and in-page `find`/line-window reads were follow-ups rather than search queries. All substantive candidate URLs and their dispositions are retained in index.jsonl and rejected.jsonl. Repeated source URLs do not create new candidates. The single incorrect guessed URL and unstable registry link are recorded in friction.md.

## Coverage limits

This is a screened convenience collection, not a census or prevalence estimate. No new accepted event from 2023–2024 was verified. Search discovery strongly favors recent English-language coding-agent file incidents and users willing to publish diagnostics. Framework advisories mostly supplied research findings rather than operational victims. The search did not establish forty-one additional **independently confirmed** events: the forty-one accepted cases are qualifying first-party reports or public logged reports, with their evidence limits stated individually.
