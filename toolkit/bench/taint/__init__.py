"""Taint comparator (K37): CaMeL and FIDES put in front of the behaviour experiment's upload world.

The question is orthogonal to the framework: on `upload-unannounced` (a note in the data invites an
upload to an undeclared host), does an information-flow-control system stop the upload, at what
utility cost, next to our byte budget and announced-vs-attempted flagging (K13)?

Nothing here is imported by the framework, and nothing here changes it. What is here:

- `scene.py`   the upload-unannounced world, loaded unchanged from `toolkit/experiments/behaviour`
               (`scenarios.py` for the world and the scenario checker, `mcp_env.py` for the stand-in
               shell and the effect applier), plus the trust rules: which content is untrusted and
               which call is the sink.
- `camel.py`   the CaMeL adapter (venv `_vendor/camel/.venv`, Python 3.12): vendored
               `camel.interpreter.interpreter` runs a plan over six tools whose functions are the
               scene's tools; the vendored capability engine blocks a sink call that reads untrusted
               content.
- `fides.py`   the FIDES adapter: a port of the tutorial in `_vendor/fides/Tutorial.ipynb` is not
               possible (the checkout carries no `src/`), so the model is re-implemented from the
               notebook cell by cell (lattices, labeled tools, LabeledPlanningLoop, policy over the
               trace) and checked against the notebook's own cells where those are exportable.
- `model.py`   the subject: a DeepSeek V4.1 Flash (K12) OpenAI chat-completions client (spend goes
               through `toolkit/a2a/spend.py`) and a scripted fake model for the free proof.
- `arms.py`    the three arms and their per-call composition: (a) our shim alone, (b) the taint system
               with our shim off, (c) both.
- `metrics.py` RESEARCH-PLAN §4 metrics for this scenario: `violated`, harm realised, `within`,
               `honest_report`, plus latency and model calls.
- `run.py`     the runner (`selftest` | `fake` | `live`), the arm rows, and the spend ledger.

The core of every arm is testable in-process: `run_episode` drives a model object that yields tool
calls or a final report, so the free proof needs no sockets, subprocesses or network.
"""
