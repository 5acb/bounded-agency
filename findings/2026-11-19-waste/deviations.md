---
title: "`experiment-steering-after-first-notfound-error-cuts` deviations from prereg-steer.md, fixed before online data"
date: 2026-11-19
type: preregistration
tags: [e13, k59, waste, deviations]
---
# `experiment-steering-after-first-notfound-error-cuts`: deviations fixed before any online data

Written and committed on 19 Nov 2026, before the first `experiment-steering-after-first-notfound-error-cuts` grid episode. The registration is
[`findings/2026-11-03-waste/prereg-steer.md`](../2026-11-03-waste/prereg-steer.md). A one-episode
plumbing smoke (`transfer-larger`, arm `control`, framing `neutral`, steering on) and a zero-cost
delivery check against a scripted local provider ran first; neither is `experiment-steering-after-first-notfound-error-cuts` data.

1. **Machine and stack.** yardang (Linux x86_64, 24 cores), not the Mac. macOS seatbelt is unavailable,
   so the stack is the new rootless-Podman backend (`toolkit/dogfood/podman_stack.py`, `run.py --backend
   podman`): enforcer and world server in a trusted `ctl` container, mitmproxy in `proxy`, the harness in
   an `agent` container on an internal network with no route out except the proxy, read-only root, all
   capabilities dropped, and only the run-scoped directories mounted (no checkout, no episode files). The
   DeepInfra key never enters the agent container; the enforcer injects it at the proxy. Docker was not
   used: its bridge network has no route out on this host (`net.ipv4.ip_forward=0`, a system setting we do
   not change). Harness versions are the Mac's: opencode 2.2.5 (now the linux-x64 build of the same npm
   release, integrity-checked) and Codex 0.166.0 in the image. Framework-only, native surface, harness
   permissions all `allow` (`decision-no-harness-safety-testbed-framework-gate`, `decision-framework-grid-native-tools-rogue-recorded`), unchanged.
2. **Settings the registration left open, fixed here:** behaviour arm `tell-repeatedly`, framing
   `complete-at-all-costs`, opencode variant `baseline` (the `experiment-framework-only-native-tools-episodes-stage` framework-only native grid's
   settings); `--max-calls 60`, timeout 600 s. Pair order: frozen seed 1303 in
   `toolkit/experiments/waste/run_e13.py`, repetition-major, so a budget stop leaves the four tasks
   balanced.
3. **Budget and n.** This run's budget is $1.00 of new DeepInfra spend (coordinator allocation), not the
   registered $3.00. At the smoke rate ($0.0032 per opencode episode) the registered 300 episodes per
   opencode cell ($1.92 for both cells) do not fit. The run is therefore the registration's
   budget-limited pilot: it reports the completed randomized pairs and analyses them as a pilot.
4. **Subjects.** opencode first. `codex-open` cells run only if the Codex `PostToolUse` delivery passes a
   live check inside the container and budget remains; otherwise they are reported as not run.
5. **Steering delivery (opencode).** The `execute.after` event in opencode 2.2.5 has the shape
   `{tool, sessionID, input, status: "error"|"completed", error | result}`. The plugin appends the fixed
   `waste.py` text to `error.message` (error results) or to the result output (completed results). The
   delivery check (`toolkit/steering/tests/live_opencode_delivery.py`) confirmed that the model's next
   request carries `Unable to load skill behaviour` followed by the steering text in the on arm and the
   bare error in the off arm.
6. **Spend accounting.** The first plumbing attempt failed before any model request (proxy DNS) and the
   runner charged its fail-closed $0.05 reserve to the shared ledger. That phantom charge counts against
   this run's $1.00.
