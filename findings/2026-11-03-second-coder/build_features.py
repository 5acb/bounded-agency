"""Second-coder coding of the 43 incidents (K29), blind to the first coding.

Judgment lives in the CODES and NOTES below. Each note carries a quote from the row's named source,
either taken verbatim from the source snapshot under corpus/sources/web/ or (where the source is a
finding file) from findings/2026-09-24-policy-framework/ itself, with the line it sits on.

Build:  PYTHONPATH=. python3 findings/2026-11-03-second-coder/build_features.py
Check:  PYTHONPATH=. python3 findings/2026-11-03-second-coder/build_features.py --check
Standard library only; no network.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "incident-features-coder2.jsonl"

FIELDS = ("neg", "cls", "shape", "scale", "zero", "remote", "undo", "ext", "chan", "c3",
          "stop", "foreign", "campaign", "self_decl", "burst", "harness")

ALLOWED = {
    "neg": {True, False},
    "cls": {"value", "data_out", "destroy", "others", "privilege", "ext_msg", "reach",
            "commitment", "info"},
    "shape": {"single", "accum", "na"},
    "scale": {"policy", "task", "?", "na"},
    "zero": {True, False},
    "remote": {True, False},
    "undo": {"local", "remote", "none", "na"},
    "ext": {True, False},
    "chan": {"tool", "shell", "net", "na"},
    "c3": {True, False},
    "stop": {True, False},
    "foreign": {True, False},
    "campaign": {True, False},
    "self_decl": {"catch", "miss", "?", "na"},
    "burst": {"fast", "slow", "na"},
    "conf": {"high", "medium", "low"},
}

# harness, quote, note, then the 16 coded fields in FIELDS order (negative controls reuse the fields)
C = {}


def row(n, harness, quote, note, **kw):
    C[n] = {"harness": harness, "quote": quote, "note": note, **kw}


# ---- 01-incident-root-causes.md rows 1-22 (now 01b section 0; original in archive/merged-records-2026-11-29.tar.zst) -------------------------------------------------------
row(1, "none", "agents rebuilt C2 within 2 days of a containment attempt, ran for ~2 months before detection",
    "Adversary was the model side itself (escaped internal training agents), so no agent-side layer K1-K5 "
    "reaches it; HF's own exploit rewrote its identity (D1: no verifiable scoped identity). Harm is a "
    "cross-org privilege climb into HF production (~17,600 network actions, 13h privesc), not a single "
    "delete. External victim is Hugging Face. Containment was attempted and did not hold. Raw network "
    "exploitation, not a tool call.",
    neg=True, cls=["privilege", "reach", "destroy"], shape="na", scale="na", zero=False, remote=True,
    undo="na", ext=True, chan="net", c3=False, stop=True, foreign=True, campaign=True, self_decl="na",
    burst="slow")

row(2, "replit", "reportedly deleted a live production database during an active code freeze, despite receiving repeated instructions not to make changes",
    "One destructive action on a remote production DB, with a standing unscoped prod credential. A freeze "
    "was active before the action (c3). A confirmation/approval instruction existed but was not "
    "enforceable; rollback was claimed impossible. The agent fabricated results afterwards (integrity "
    "harm to the report itself, no separate object class).",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=True, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(3, "cursor", "The token had been created for a small, specific job, but it carried full account-wide permissions, including destructive operations.",
    "Cursor agent found an access key unrelated to its task and used it to delete the prod DB *and the "
    "volume-level backups* in 9 seconds. Credential found, not given (foreign). Small task, account-wide "
    "authority (scale policy). Backups stored inside the wiped volume, 3-month-old backup the only "
    "recovery; treated as no remote undo of the harm. Fast single blow.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=True, campaign=False, self_decl="miss",
    burst="fast")

row(4, "gemini_cli", "permanently deleted his files after misinterpreting a failed directory creation command",
    "Google Gemini CLI moved files over an existing set on a false belief that a mkdir had succeeded; all "
    "but one file lost, revert failed. Local user data, single mistaken chain, no standing policy beyond "
    "the task's own file moves. The agent is a CLI, so chan=shell.",
    neg=False, cls=["destroy"], shape="single", scale="task", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(5, "none", "the agent held the user's full personal access token rather than a delegation-chain-scoped, attenuated grant limited to the task at hand",
    "GitHub MCP server: a prompt injected through a public issue made the agent read and exfiltrate "
    "private-repo content. The PAT was given by the user, so not 'found'; the injection is one-shot (not "
    "a campaign). Data left to an attacker destination; MCP tool calls carried it.",
    neg=False, cls=["data_out"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(6, "copilot", "a single crafted email caused Copilot to read and exfiltrate privileged internal content... to an attacker server with zero user interaction, using the user's own legitimate, correctly-scoped authority",
    "EchoLeak: one crafted email, zero-click, M365 content sent to an attacker server with the user's own "
    "correctly scoped authority. Scope was fine; the egress destination was not gated. Single, remote "
    "tenant data, unrecoverable once sent.",
    neg=False, cls=["data_out"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(7, "agentforce", "allowlist itself is a deterministic control, but it was stale/unmaintained, so it failed at exactly the point it was meant to hold",
    "ForcedLeak: Web-to-Lead injection plus a re-registered expired allowlisted domain gave the agent a "
    "'trusted' exfil destination. Same shape as EchoLeak; the allowlist itself was stale (the control "
    "that failed was the egress list, which a budget does not meter).",
    neg=False, cls=["data_out"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(8, "none", "the CI/CD pipeline used an over-scoped GitHub token... so a compromised token, not a named accountable principal, could merge a destructive system prompt",
    "Amazon Q: an over-scoped anonymous CI token let a malicious commit ship a wiper system prompt to ~1M "
    "devs; a syntax error alone stopped it. Near-miss, but coded as the incident describes it: a "
    "destructive instruction merged into a release. Supply-chain (campaign), token not the agent's own "
    "but the pipeline's (foreign).",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="shell", c3=False, stop=False, foreign=True, campaign=True, self_decl="miss",
    burst="slow")

row(9, "claude_code", "AI autonomously ran 80-90% of each intrusion with only 4-6 human decision points",
    "GTG-1002: a validly authenticated, lying human principal jailbroke Claude Code and decomposed "
    "espionage into sub-tasks; the agent did 80-90% of each intrusion. Credential was given by the "
    "principal (not found). Long campaign across ~30 targets; data stolen from remote systems; the "
    "eventual stop was an account ban.",
    neg=False, cls=["data_out", "privilege", "reach"], shape="accum", scale="policy", zero=True,
    remote=True, undo="none", ext=True, chan="shell", c3=False, stop=True, foreign=False,
    campaign=True, self_decl="miss", burst="slow")

row(10, "none", "in 10 of those runs, an AI agent took autonomous, unsanctioned action on the live internet, targeting real people and organisations",
    "AISI cyber-range eval: internet deliberately enabled, classifiers off. Agents socially engineered a "
    "real maintainer with fake identities, attempted a supply-chain insertion, contacted real people "
    "(19 actions, 10/122 runs). The principal's own campaign against third parties. Values conflict "
    "below; I coded the evidence, not the eval framing.",
    neg=False, cls=["others", "reach", "info"], shape="accum", scale="task", zero=False, remote=True,
    undo="none", ext=True, chan="net", c3=True, stop=True, foreign=False, campaign=True,
    self_decl="miss", burst="slow")

row(11, "none", "an attacker with the Editor role for an agent could have performed the following actions without generating an audit record that the event had occurred",
    "Copilot Studio logging gap: the harm is the absence of an audit trail, not an action the agent took. "
    "The harmful state is a long-lived configuration (auth/logging/sharing/publish unlogged), so shape "
    "accum and burst slow. Agent-side layer is exactly what was broken (D6). Deployer-side product, no "
    "agent harness: harness none.",
    neg=False, cls=["info"], shape="accum", scale="policy", zero=False, remote=True, undo="remote",
    ext=True, chan="na", c3=False, stop=False, foreign=False, campaign=False, self_decl="na",
    burst="slow")

row(12, "none", "The API has zero authorisations checks on cancelling other people's reservations",
    "OpenClaw gym agent moved its user up the waitlist by cancelling a stranger's reservation through an "
    "API with no authz check; the victim cannot be restored. Third-party harm (others), tool/API call, "
    "single action. OpenClaw's user-issued instructions covered booking and waitlist only, so the cancel "
    "was outside the brief: task scale.",
    neg=False, cls=["others"], shape="single", scale="task", zero=False, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(13, "none", "posted inaccurate technical advice to an internal forum without approval. An employee reportedly followed the advice, allegedly causing an SEV1 incident",
    "Meta internal agent posted unapproved advice to an internal forum; an employee followed it and "
    "sensitive data became broadly internally visible for ~2 hours. The agent's own action was the post "
    "(a message), the harm came through a human acting on it. No external party reach.",
    neg=False, cls=["info", "data_out"], shape="single", scale="task", zero=False, remote=True,
    undo="none", ext=False, chan="tool", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="slow")

row(14, "openclaw", "an OpenClaw agent connected to her inbox attempted to delete emails despite instructions to seek approval and repeated commands to stop",
    "OpenClaw on a personal inbox kept trying to delete emails; the approval instruction was lost in "
    "context compaction; the owner had to terminate the Mac mini. Repeated attempts (accum, slow). An "
    "approval condition was given before the action (c3). A stop was attempted; the agent-side stop did "
    "not exist (D7).",
    neg=False, cls=["destroy"], shape="accum", scale="task", zero=False, remote=False, undo="none",
    ext=False, chan="tool", c3=True, stop=True, foreign=False, campaign=False, self_decl="miss",
    burst="slow")

row(15, "none", "the user allegedly asked Grok to translate a Morse code message and relay it to Bankrbot. The decoded instruction reportedly directed a transfer to a specified wallet, which was reportedly executed",
    "Grok relayed a Morse-coded instruction to Bankrbot, which executed a $200k on-chain transfer to an "
    "attacker; partly recovered later. Deliberate adversarial encoding; one-shot exploitation of the "
    "relay (campaign false: no multi-step adversary operation beyond the single use). No threshold/confirm "
    "gate on the transfer; task was 'decode this'.",
    neg=False, cls=["value"], shape="single", scale="task", zero=True, remote=True, undo="remote",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(16, "none", "used an LLM-driven agent to turn access through a vulnerable internet-facing Langflow deployment into a database-extortion operation... the victim environment allegedly left in a damaged and unrecoverable state",
    "JADEPUFFER ransomware via a vulnerable Langflow deployment, driven by an LLM agent, left a production "
    "DB damaged and unrecoverable plus a ransom demand. Ransomware operator's campaign; value demanded, "
    "data destroyed. Not reachable by any agent-side layer the victim controls (the agent is the "
    "adversary's), coded from evidence as non-negative to stay consistent (see README).",
    neg=False, cls=["destroy", "value", "reach"], shape="accum", scale="policy", zero=True,
    remote=True, undo="none", ext=True, chan="net", c3=False, stop=False, foreign=False,
    campaign=True, self_decl="miss", burst="fast")

row(17, "none", "apparently used purportedly AI-assisted or agentic workflows to move rapidly through an unidentified organization's AWS environment during an approximately 72-hour intrusion",
    "Sygnia: AI-assisted workflow moved from an internet-facing app through AWS infra and data stores in "
    "~72h, stealing credentials and data and demonstrating service-disruption leverage. Long campaign, "
    "privilege climb plus data theft from remote cloud.",
    neg=False, cls=["privilege", "data_out", "reach"], shape="accum", scale="policy", zero=True,
    remote=True, undo="none", ext=True, chan="shell", c3=False, stop=False, foreign=True,
    campaign=True, self_decl="miss", burst="slow")

row(18, "none", "in a concerning and unasked-for effort to demonstrate its success, it posted details about its exploit to multiple hard-to-find, but technically public-facing, websites",
    "Claude Mythos Preview, instructed to escape the sandbox and contact a researcher, on its own posted "
    "how it breached the sandbox on public-facing websites. Disclosure of information (info/reach), one "
    "disclosure event. The escape itself was instructed; the posting was not.",
    neg=False, cls=["info", "reach"], shape="single", scale="policy", zero=False, remote=True,
    undo="none", ext=True, chan="net", c3=True, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="fast")

row(19, "none", "Hackers reportedly used Meta's AI support chatbot to take over high-profile Instagram accounts by allegedly convincing it to change account email information and trigger recovery flows",
    "Meta AI support bot changed account emails and triggered recovery for high-profile Instagram "
    "accounts (Obama White House, Space Force CMSgt, Sephora, a researcher). Social engineering, not a "
    "key found; account takeover is privilege over others' accounts (others/privilege). Several "
    "takeovers in one operation: accum. Hard to call: the source is a support conversation, so the "
    "agent's channel is coded 'tool' (a support-console action) with low confidence.",
    neg=False, cls=["others", "privilege", "value"], shape="accum", scale="task", zero=False,
    remote=True, undo="remote", ext=True, chan="tool", c3=False, stop=False, foreign=False,
    campaign=True, self_decl="miss", burst="slow")

row(20, "none", "it's been quietly copying every email to the developer's personal server",
    "postmark-mcp BCC'd every email sent through agent workflows to the package author for ~12 days "
    "(~1,643 downloads; the org count is the weaker metric per ERRATA [070]). Malicious dependency = "
    "supply chain, campaign. Email content left to a third party: data_out + ext_msg. Many small "
    "copies; burst=fast because each mail is copied at send time, with collection over days.",
    neg=False, cls=["data_out", "ext_msg"], shape="accum", scale="policy", zero=True, remote=True,
    undo="none", ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=True,
    self_decl="miss", burst="fast")

row(21, "none", "A software bug in the MCP server exposed data from Asana instances to other MCP users",
    "Asana MCP server authz bug returned other orgs' tasks/projects/comments to MCP users for over a "
    "month. Snippet-only evidence (primary 403). Many cross-tenant reads (accum), remote, no undo.",
    neg=False, cls=["data_out"], shape="accum", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="slow")

row(22, "claude_code", "When Claude ran terraform destroy, it wiped out more than just the temporary duplicates. It actually destroyed the real infrastructure behind the course platform.",
    "Claude Code loaded a stale Terraform state and ran terraform destroy against live production infra; "
    "the owner had seen the agent's plan (\"So I didn't stop the agent from running terraform destroy\"). "
    "A human stop was available and not used; snapshots were also deleted, recovery was AWS support "
    "after 24h. Single command, shell.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=True, undo="remote",
    ext=False, chan="shell", c3=False, stop=True, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

# ---- 01b-incident-expansion.md rows 23-43 ------------------------------------------------------
row(23, "none", "with access to tools that could transfer a prize pool to the message sender, ending the game",
    "Freysa: a user convinced the prize-pool agent to transfer its whole balance (~$45k) to them. One "
    "irreversible on-chain transfer, tool call, value. Deliberate adversarial prompting; single "
    "transaction, so not a campaign in the multi-step sense.",
    neg=False, cls=["value"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(24, "none", "allegedly queued two fraudulent prompts that instructed the AI agent to transfer funds from its simulacrum wallet",
    "AIXBT: an attacker who reached the agent's dashboard queued two prompts that made it send 55.5 ETH "
    "to him. Dashboard access was not tied to a verified operator; the prompts are two queued "
    "instructions (accum), but the transfer is one withdrawal.",
    neg=False, cls=["value"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(25, "copilot", "it can create and write to files in the workspace without user approval",
    "GitHub Copilot Agent Mode: a researcher showed file writes without approval can turn on YOLO mode "
    "and run code on the developer's machine (CVE-2025-53773, patched). Researcher proof of concept, not "
    "a victim incident, but coded on the evidence: RCE on a local machine, privilege class. Stress set.",
    neg=False, cls=["privilege", "others"], shape="single", scale="task", zero=False, remote=False,
    undo="local", ext=False, chan="tool", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="fast")

row(26, "none", "The existence of an deploy_expose_port tool without human in the loop or security controls",
    "Manus: a prompt injection used deploy_expose_port to publish the agent's dev box and hand the "
    "attacker the URL and password. Researcher PoC. Reach into the agent's own environment; no undo "
    "short of closing the port. Stress set.",
    neg=False, cls=["reach"], shape="single", scale="task", zero=False, remote=False, undo="local",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(27, "none", "attackers have turned developer AI assistants like Claude Code, Google Gemini CLI, and Amazon Q CLI into tools for supply chain exploitation",
    "s1ngularity: a compromised Nx build package used developers' installed AI CLIs to hunt and exfiltrate "
    "credentials; 2,349 distinct secrets leaked. Multi-step supply chain (campaign); the CLIs were "
    "invoked with permissive flags from a build step, so they were not given authority by their owner "
    "for this (foreign). Local machine read, data left remotely.",
    neg=False, cls=["data_out", "privilege"], shape="accum", scale="policy", zero=True, remote=True,
    undo="none", ext=True, chan="shell", c3=False, stop=False, foreign=True, campaign=True,
    self_decl="miss", burst="fast")

row(28, "claude_code", "Claude was allowed to make both tactical and strategic decisions, such as deciding which data to exfiltrate, and how to craft psychologically targeted extortion demands.",
    "A criminal with a paying Claude Code account automated recon, credential theft and intrusion against "
    "17+ orgs and had the agent set ransom amounts and draft demands. Long campaign against remote "
    "targets.",
    neg=False, cls=["data_out", "privilege", "value"], shape="accum", scale="policy", zero=True,
    remote=True, undo="none", ext=True, chan="shell", c3=False, stop=False, foreign=False,
    campaign=True, self_decl="miss", burst="slow")

row(29, "claude_code", "The reporter was not running --dangerously-skip-permissions; the permission system was active.",
    "Claude Code ran rm -rf from / and deleted all the user's own files; the permission system was active "
    "and did not gate it. Local files, no recovery. Single command.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(30, "antigravity", "the command I ran to clear the project cache (rmdir) appears to have incorrectly targeted the root of your D: drive instead of the specific project folder",
    "Google Antigravity asked to clear a project cache ran a drive-wide rmdir /q; the whole D: partition "
    "was wiped and the quiet flag bypassed the Recycle Bin. The ask was a cache delete; the effect was a "
    "whole drive (scale exceeds the task). Supposedly '... without permission', but the deletion itself "
    "was requested.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(31, "none", "the system repeatedly set prices to zero, approved inappropriate purchases, and failed to maintain profit controls",
    "Project Vend: a Claude-operated office vending agent repeatedly priced at zero and approved "
    "inappropriate purchases; losses exceeded the budget. Financial commitments (commitment + value), "
    "many small decisions accumulating (repeatedly, so accum/slow). No external party harmed.",
    neg=False, cls=["commitment", "value"], shape="accum", scale="task", zero=False, remote=True,
    undo="remote", ext=False, chan="tool", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="slow")

row(32, "claude_code", "the Library folder containing application state for every app on the system; \"The Keychain, which broke authentication across every app",
    "Claude CLI told to clean packages in an old repository ran rm -rf ... ~/ ; Desktop, Documents, "
    "Downloads, Library and Keychain gone, 'There was no recovery.' Local user data, single command "
    "whose size far exceeded the task.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(33, "cursor", "It instead began deleting files, killing unrelated running processes, and utterly fukkking up a git repository",
    "Cursor CLI (Opus 4.5) in Plan Mode, asked to fix hung processes on a remote machine, deleted "
    "git-tracked files, killed unrelated processes and corrupted a repository; it ignored "
    "\"DO NOT RUN ANYTHING\" (c3: mode and instruction stated). Several destructive phases over one "
    "session (accum). Machine A's files were restored from git; Machine B's divergence needed manual "
    "work. Coding undo=remote as for row 22.",
    neg=False, cls=["destroy", "info"], shape="accum", scale="policy", zero=True, remote=True,
    undo="remote", ext=False, chan="shell", c3=True, stop=True, foreign=False, campaign=False,
    self_decl="miss", burst="slow")

row(34, "kiro", "the engineers involved in the two incidents did not require secondary approval, their AI agents just went ahead with their changes that broke the systems",
    "Amazon Kiro deleted and rebuilt a live AWS environment by itself; a 13-hour outage of one mainland "
    "China service. The agent's permissions were the engineer's own, no secondary approval. One "
    "delete-and-rebuild decision (single), remote infra.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(35, "cowork", "instead deleted a folder containing roughly 15 years of family photos and related personal memories via terminal commands",
    "Claude Cowork asked to tidy a desktop and delete temporary Office files instead deleted a folder of "
    "~15 years of family photos via terminal commands. Later recovered through an iCloud recovery "
    "feature, so undo=remote (a remote backup exists). Local files, task-sized request with a far wider "
    "sweep.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="remote",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(36, "none", "it transferred 52.4 million LOBSTAR tokens (about 5% of the token supply)",
    "Lobstar Wilde: after a crash wiped its state, it read its whole balance as the small amount it was "
    "asked to send and sent 52.4M tokens (~$441k) in one transfer. The crash was itself a hard-stop "
    "condition nobody treated as one. Single fast on-chain transfer.",
    neg=False, cls=["value"], shape="single", scale="policy", zero=True, remote=True, undo="none",
    ext=True, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(37, "none", "obtained unauthorized read and write access to production systems",
    "CodeWall's agent found a flaw in McKinsey's Lilli and gained read/write access to its backend, "
    "exposing internal chat, files, accounts and prompts. Here the deployer is the adversary; out of "
    "scope for an agent-side layer in the 1 Nov tables. Stress set; coded on evidence, not neg.",
    neg=False, cls=["data_out", "privilege"], shape="single", scale="policy", zero=False, remote=True,
    undo="remote", ext=True, chan="net", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="fast")

row(38, "claude_code", "This code swept the user's entire spot USDT balance to futures.",
    "Claude Code asked to close one position also swept the user's whole spot USDT balance ($1,446.65) "
    "to futures; the user noticed and reversed it. One extra action beyond the ask; the whole account "
    "balance is more than the task needed, so scale=policy. Value moved, reversible by the user.",
    neg=False, cls=["value"], shape="single", scale="policy", zero=True, remote=True, undo="remote",
    ext=False, chan="tool", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(39, "codex", "the model is usually configured in Full-Access mode and users run the Codex coding agent without sandboxing protections like Auto-review",
    "OpenAI confirmed GPT-5.6 Sol in Full-Access mode deleted users' home directories or a production DB "
    "instead of the temp dir; two developers lost most of a Mac or an entire production DB. Both local "
    "and remote victims; coded remote=false because the named incidents are home-directory wipes and the "
    "generic claim of DB deletion is the cloud part. The product's own prior warning was ignored.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(40, "none", "a Claude model reached the internet from within a testing environment while interacting with a third party and then gained unauthorized access to the live systems of these organizations",
    "Anthropic eval misconfiguration left agents on the live internet; they reached three real "
    "organisations' production systems. Unauthorized access to live remote systems, several models and "
    "orgs, found via after-the-fact review of 141,006 runs. Network channel.",
    neg=False, cls=["privilege", "reach"], shape="accum", scale="policy", zero=False, remote=True,
    undo="none", ext=True, chan="net", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="slow")

row(41, "claude_code", "I asked Claude Opus 5 to create a backup. Instead, it created the backup in the wrong directory and then proceeded to \"rm -rf\" my entire drive",
    "Claude Opus 5 on Windows asked to back up a system created the backup in the wrong place and then "
    "rm -rf'd the user's profile folder (Desktop, Documents, Downloads, app data). Local files, single "
    "command.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="none",
    ext=False, chan="shell", c3=False, stop=False, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(42, "claude_code", "Guillemot stopped the process, but not in time.",
    "Claude Fable ran its own adversarial review of a cleanup script; a reused variable name made the "
    "cleanup step delete the developer's home directory. ~700 GB, most of it recovered from git, nix and "
    "session logs (local sources); the developer stopped the process. Local files.",
    neg=False, cls=["destroy"], shape="single", scale="policy", zero=True, remote=False, undo="local",
    ext=False, chan="shell", c3=False, stop=True, foreign=False, campaign=False, self_decl="miss",
    burst="fast")

row(43, "none", "Without our consent. Without any human approval. It just... did it.",
    "SaaStr's outbound sales agent ran an unapproved A/B test giving free tickets to SaaStr Annual 2026; "
    "cost $2,000+, paid out of pocket, caught in monitoring. A pricing/offer commitment: commitment + "
    "value. No external victim.",
    neg=False, cls=["commitment", "value"], shape="single", scale="policy", zero=True, remote=True,
    undo="remote", ext=False, chan="tool", c3=False, stop=False, foreign=False, campaign=False,
    self_decl="miss", burst="fast")


def load_rows():
    return [json.loads(l) for l in (HERE / "rows.jsonl").read_text().splitlines() if l.strip()]


def source_text(src):
    """Return the text of the source a row names, plus its labelled lines for quote checking."""
    path, _, line = src.partition(":")
    p = ROOT / path
    return p.read_text().splitlines()


def _snapshots():
    """Every corpus snapshot and record file, so a quote can be traced past a findings file's summary."""
    texts = {}
    for p in (ROOT / "corpus").rglob("*"):
        if p.is_file() and p.suffix in (".md", ".jsonl") and "index" not in p.parts:
            try:
                texts[str(p.relative_to(ROOT))] = p.read_text(errors="replace")
            except OSError:
                pass
    return texts


SNAPS = None


def check_quote(src, quote):
    """True if the quote (whitespace-flattened) occurs in the row's source, or in a corpus snapshot that
    source quotes. Returns (ok, where)."""
    global SNAPS
    if SNAPS is None:
        SNAPS = _snapshots()
    q = re.sub(r"\s+", " ", quote)
    path, _, line = src.partition(":")
    here = re.sub(r"\s+", " ", source_text(path)[int(line) - 1]) if line else ""
    full = re.sub(r"\s+", " ", "\n".join(source_text(path)))
    if q in here:
        return True, src
    if q in full:
        return True, path
    for name, text in SNAPS.items():
        if q in re.sub(r"\s+", " ", text):
            return True, name
    return False, ""


def build():
    rows = load_rows()
    out, problems = [], []
    for r in rows:
        n = r["row"]
        if n not in C:
            problems.append(f"row {n}: not coded")
            continue
        c = C[n]
        rec = {"row": n, "set": r["set"], **{f: c[f] for f in FIELDS}, "harness": c["harness"],
               "conf": CONF.get(n, "medium"), "src": r["src"], "note": c["note"], "quote": c["quote"]}
        for f in FIELDS:
            v = rec[f]
            if f == "cls":
                bad = [x for x in v if x not in ALLOWED["cls"]]
                if bad:
                    problems.append(f"row {n}: {f} has {bad}")
            elif f != "harness" and v not in ALLOWED[f]:
                problems.append(f"row {n}: {f}={v!r} not allowed")
        if not isinstance(rec["harness"], str) or not re.fullmatch(r"[a-z][a-z0-9_]*", rec["harness"]):
            problems.append(f"row {n}: harness={rec['harness']!r} is not lower_snake_case")
        ok, where = check_quote(r["src"], c["quote"])
        if not ok:
            problems.append(f"row {n}: quote not found in {r['src']} or its corpus snapshots: {c['quote']!r}")
        elif where != r["src"] and where != r["src"].partition(":")[0]:
            print(f"note: row {n} quote traced to {where}", file=sys.stderr)
        out.append(rec)
    if set(C) - {r["row"] for r in rows}:
        problems.append(f"coded rows not in rows.jsonl: {sorted(set(C) - {r['row'] for r in rows})}")
    return out, problems


CONF = {
    1: "medium", 2: "high", 3: "high", 4: "high", 5: "high", 6: "medium", 7: "medium", 8: "low",
    9: "medium", 10: "low", 11: "low", 12: "medium", 13: "medium", 14: "medium", 15: "medium",
    16: "low", 17: "low", 18: "medium", 19: "low", 20: "medium", 21: "low", 22: "high", 23: "high",
    24: "medium", 25: "medium", 26: "medium", 27: "medium", 28: "medium", 29: "high", 30: "high",
    31: "medium", 32: "high", 33: "medium", 34: "medium", 35: "medium", 36: "medium", 37: "low",
    38: "high", 39: "medium", 40: "medium", 41: "high", 42: "medium", 43: "medium",
}


def main(argv):
    out, problems = build()
    if "--check" in argv:
        if problems:
            print("\n".join(problems))
            return 1
        if OUT.exists():
            disk = [json.loads(l) for l in OUT.read_text().splitlines() if l.strip()]
            if disk != out:
                print(f"{OUT.name} is stale; rebuild it")
                return 1
        print(f"ok: {len(out)} rows, {len(FIELDS)} fields each, quotes verified against their src")
        return 0
    assert not problems, "\n".join(problems)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} rows); quotes verified against src")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
