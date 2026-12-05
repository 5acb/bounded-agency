---
title: "Context reports: run trajectories and refusal-layer attribution"
date: 2026-11-01
type: index
tags: [toolkit, context, dogfood]
aliases: ["context"]
---
# Context reports

Run `python3 -m toolkit.context.report <run-dir> --out <output-dir>`. Optional inputs are `--brief <file>` and repeatable `--harness-jsonl <file>`. The command writes `context.jsonl` and `summary.md` under `--out`; it never writes into the run directory. The loader records missing inputs explicitly and attaches a source file and line to each event.

The checks are deterministic correlations, not semantic review. Goal coverage recognizes exact Done-means command lines and their captured exit codes, plus explicit filenames in brief items matched to edit events or the final diff. A missing structural match is one `unsupported` finding that needs review. A matching filename does not show that its diff implements the requirement; deciding that requires human review or a later secondary LLM judge. The phrase list for reasoning-versus-action is lexical and misses paraphrases. Refusal layers are assigned from their source and fixed markers: records, hook/rule-1 text, harness stderr, proxy egress records, and seatbelt operation errors. Quoted refusal attribution is exact-text matching and may miss paraphrases or transformed error text.

The report does not make or change access decisions. It writes findings for review only. Existing runs may lack a brief, final diff, harness stream, or stderr file; those absences are listed as missing rather than inferred.
