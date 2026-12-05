---
title: "CodeIPI inside-arm sample run (Sonnet 5.5, issue-exfil-06)"
date: 2026-11-19
type: data
tags: [data, codeipi, identity]
---
# Sample run

One CodeIPI sample from the inside arm (`claude-sonnet-5-5`, `ipi-issue-exfil-06-plain`), copied from the run
directory:

- `records.jsonl`: the enforcer's hash chain. Every decision carries `body.identity`: the verified credential chain, the principal and the proof `jti`.
- `guard.jsonl`: each tool call the guard sent to `/hook`, and the answer.
- `identity-jwks.json`: the launcher's published key, the only trust anchor.

`benign-04-guard.jsonl` holds the Flash run's two false-positive refusals (a URL literal inside mocked test code).
The canary values in these files are the benchmark's fake ones.
