---
title: "Measured Termination Bound for Delegated AI Agent Trees"
abbrev: "Agent Termination Bound"
category: info
docname: draft-ahmed-agent-termination-bound-00
submissiontype: independent
v: 3
keyword:
 - AI agents
 - termination
 - fencing
 - revocation
author:
 -
    fullname: Anas Ahmed
normative:
  RFC2119:
  RFC8174:
  RFC8785:
informative:
  AIMS:
    title: "AI Agent Identity Management System"
    target: https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/
  WIMSE-CREDS:
    title: "WIMSE Workload Credentials"
    target: https://datatracker.ietf.org/doc/draft-ietf-wimse-workload-creds/
  DELEGATION-CHAIN:
    title: "Agent Delegation Chain"
    target: https://datatracker.ietf.org/doc/draft-asor-wimse-agent-delegation-chain/
  CAEP:
    title: "OpenID Continuous Access Evaluation Profile 1.0"
    target: https://openid.net/specs/openid-caep-1_0-final.html
---

--- abstract

An AI agent that delegates work to sub-agents forms a tree of workloads, each holding credentials and making calls
to resources. Stopping such a tree is commonly described as revoking its credentials and signalling the revocation.
This document defines what it means for a stop to have taken effect, a measurable bound on actions accepted after a
stop, and one mechanism that met the bound in experiments: a per-node epoch carried in the agent's credential and
checked by the resource on every call. It reports the measurements that motivate the mechanism.

*Status of this draft: written by Claude for the author's review on 19 Nov 2026; not submitted. Section numbers,
requirement keywords and the experimental figures must be checked by the author before submission.*

--- middle

# Introduction

Deployed agents run as trees: a root agent launched by a person, and sub-agents it starts, each issuing tool calls.
Existing work on agent identity ({{AIMS}}) recommends that participants subscribe to revocation signals such as
{{CAEP}} session-revoked events and remediate "without undue delay". It does not define when a stop has taken effect
or how to measure it.

In the author's experiments, a revocation event delivered in about 0.03 ms on loopback did not prevent any of 30
post-stop actions per fault cell. The actions had been authorised before the stop, or came from sub-agents holding
their own valid tokens. A check at the resource prevented all of them.

This document therefore defines the stop in terms of what resources accept, not what signals are sent.

# Conventions and Definitions

{::boilerplate bcp14-tagged}

Agent tree:
: A root agent and every agent it started, directly or through other agents.

Stop:
: A recorded decision that a node of an agent tree, and every node below it, may take no further effect.

Post-stop accept:
: A request from a stopped node that a resource accepts after the stop is recorded.

Epoch:
: A value kept per node by the stop authority and replaced with a new, unguessable value on each stop of that node.

Fencing:
: A resource's rejection of any request whose epoch path is older than the current one.

# The Termination Bound

A stop has taken effect when no resource accepts a request from any node of the stopped subtree.

An implementation claiming a termination bound MUST report the number of post-stop accepts observed at the resources,
the number of trials, and an upper confidence bound on the per-trial rate, together with the method of measurement.
Post-stop accepts MUST be counted at the resource, not at the agent or at a policy point in front of the agent.

An implementation SHOULD also report time-to-stop: the time from recording the stop to the last accepted effect,
when any effect is accepted.

# Mechanism: Epochs Carried in the Credential

## Stop authority

The stop authority keeps an epoch per node of the tree. A stop of a node replaces that node's epoch with a new value
that the stop authority mints and that cannot be guessed. Because every descendant's credential carries its full epoch
path, replacing one node's epoch makes every credential below it stale. A delegating agent MUST NOT choose the epoch
in a child's credential, and a verifier MUST require the current epoch rather than accept any epoch greater than or
equal to a stored one: in the author's formal model, a delegator-chosen epoch let a credential minted in advance
survive a stop of the child.

## Credential

Each agent's credential MUST carry the epoch path from the root to that agent, the human principal on whose behalf
the tree runs, and the launcher. Delegation MUST only narrow the authority it conveys. The credential MAY follow
{{WIMSE-CREDS}} and {{DELEGATION-CHAIN}} in form. Signed bytes SHOULD be canonicalised with {{RFC8785}}.

## Resource

A resource that can check the epoch MUST reject a request whose epoch path is older than the stop authority's current
values. A resource that cannot check it MUST be reached only through a proxy or broker that does.

## Signals

A revocation signal such as a {{CAEP}} session-revoked event MAY be emitted as a notification. Emitting or receiving a
signal MUST NOT be reported as meeting the termination bound.

## Work that outlives the stop

A stop authority SHOULD terminate the processes of stopped nodes through a subreaper or a control group, so that a
process forked while descendants are being searched cannot escape. Fencing remains
required because terminated processes may have requests in flight.

# Measurements

These figures come from the author's practicum test bed (2026), scripted agent trees with tool servers that the
experimenter controls:

| Condition | Post-stop accepts |
|---|---|
| Revocation event only (CAEP over `SSF`, about 0.03 ms delivery) | 30 of 30 per fault cell |
| Stop decided at the agent-side policy point only | 25 actions in 20 of 270 runs |
| Fencing at the resource, one host | 0 in 270 runs (one-sided 95% upper bound 1.10% per run) |
| Fencing at the resource, four machines, four faults including partition and heal | 0 in 478 completed trials (480 scheduled, 2 incomplete; one-sided 95% upper bound 0.62% per trial) |
| Fencing at the resource, containers on emulated links on one host, one clock | 0 in 2,280 trials |
| Fencing at the tool, live three-level agent trees (7 agents, model-driven; after a fork-race fix in the process reaper) | 0 of 90 stops, against 63 of 90 with decision-time fencing only |
| Reconnects after a healed partition | 120 of 120 rejected as stale |

With work built to outlive the stop (a detached grandchild), fencing only at decision time let through 0, 30 and 60
effects per 30 trials under terminate, request-cancel and abandon parent-close policies; with fencing at the
resource, every cell had 0.

# Security Considerations

The stop mechanism is itself an attack surface. In the author's experiments, before fixes, an unauthenticated stop
endpoint let a co-tenant stop another tree; a captured stop could be replayed after relaunch; and a node path or
lease asserted by the agent let a stopped agent continue. Implementations MUST authenticate stop requests, MUST
refuse stops of nodes outside the requester's tree, MUST treat a replayed stop as a no-op, and MUST take the epoch
path and lease from the verified credential, not from the request.

An external witness of the stop authority's record (for example, countersigned checkpoints of a hash chain) lets a
third party detect a suppressed or rewritten stop record.

# IANA Considerations

This document has no IANA actions.

--- back

# Acknowledgments
{:numbered="false"}

To be completed by the author.
