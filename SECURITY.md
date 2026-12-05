---
title: "Security policy"
date: 2026-11-19
type: state
tags: [state, release, security]
---
# Security policy

This repository is research code for a practicum on enforcing limits on AI agents. It is not a
supported product, and no version receives security updates.

## Reporting a vulnerability

Report suspected vulnerabilities in the code, or secrets or personal data committed by mistake,
privately through GitHub's **Report a vulnerability** button on the repository's *Security* tab
Do not open a public
issue.

Include the file and commit, what an attacker could do, and how to reproduce it. Expect an
acknowledgement within 14 days.

## Scope

In scope: code under `toolkit/` and `state/scripts/`, and any credential or personal data found
anywhere in the repository or its history.

Out of scope: the test beds' deliberately unsafe fixtures and scenarios (they model incidents), the
example tokens printed in archived specifications under `corpus/sources/`, and the fixed keys that
ship with benchmark task images.

## Use of the toolkit

The broker, proxy, sandbox and enforcer were built to measure enforcement in experiments. The demo
decider in `toolkit/broker` is an allow-all stub. Do not rely on any component to protect a
production system.
