---
title: "Paper: Bounded Agency"
date: 2026-11-29
type: index
tags: [index, moc, paper]
aliases: ["paper"]
---
# paper/

The paper: *Bounded Agency: Sink-Side Enforcement of Cumulative Effect Budgets and Fenced Stops for AI Agents*,
version 1.2.1 of 8 Dec 2026, in [draft.tex](draft.tex), built as [bounded-agency-v1.2.1.pdf](bounded-agency-v1.2.1.pdf). It carries the results of the whole project including the 28–29 Nov bounded-agency campaign
(about 50 pages with the appendices); the account of the project in prose is the root [README](../README.md).

**Build.** `cd paper && xelatex draft.tex`, run twice (the bibliography is inline; no BibTeX). The released PDF is kept as `bounded-agency-v1.2.1.pdf`; `draft.pdf` is not tracked. `draft.tex` inputs
[appendix-record.tex](appendix-record.tex) and includes the figures under `journey/figures/`. 

**Structure.** Section 1 introduces; Section 2 is the catalogue of every contribution, finding, negative result,
vulnerability found and lesson; then threat model, design (with the sink properties), implementation, evaluation
(with the 28–29 Nov campaign), the nine policy requirements, related work and limitations. Appendix A maps each result to its committed source; the next appendix is
[appendix-record.tex](appendix-record.tex), the research record as it stood on 4 Nov 2026, kept as written and
labelled as historical (its numbers are superseded by the main text where they differ).

**Open item.** No number placeholders (`\tbd`) remain. The AI-use statement before Appendix A is a draft with
bracketed choices for the author to complete before release (root README §7, item 7).

| Item | What it is |
|---|---|
| [draft.tex](draft.tex) | The paper source |
| [appendix-record.tex](appendix-record.tex) | Research record to 4 Nov 2026, `\input` by draft.tex |
| [journey/progress-tree.html](journey/progress-tree.html) | The project as a git-style tree, July to 29 Nov 2026: one lane per line of work, with recorded facts kept apart from hypotheses and links from each hypothesis to the nodes that tested it. Built from [journey/progress-tree.data.json](journey/progress-tree.data.json) with the `progress-tree` skill (`build.py data.json -o progress-tree.html --standalone`); edit the JSON, not the HTML. Open in a browser; [published copy](https://claude.ai/artifact/WMmWEEQWyfaWEukRbvtJZ7) |
| `journey/figures/` | One matplotlib script per figure (`fig_*.py`, shared `_style.py`), its PDF, and PNG previews in `preview/`; `run_all.sh` rebuilds them all. Inputs are in `journey/notes/` (`timeline.csv`, `results.csv`, `decisions.md`, `RESEARCH-PLAN.md`, restored on 29 Nov 2026 from commit `b2819e4d^`) |
| [journey/notes/](journey/notes/decisions.md) | Input notes read by the figure scripts: the decision log with sources (`decisions.md`) and the 1 Nov plan with its status cells (`RESEARCH-PLAN.md`; its status is superseded by the root README §4–§6) |
