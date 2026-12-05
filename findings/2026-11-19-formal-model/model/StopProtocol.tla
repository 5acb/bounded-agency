------------------------------ MODULE StopProtocol ------------------------------
(***************************************************************************)
(* The root stop of one agent tree, as implemented on main (d048be6).      *)
(* Each action names the code it abstracts; README.md has the full table.  *)
(*                                                                         *)
(* Tree: r -> c -> g (root, child, grandchild). One stop, of the root.     *)
(* Only the root epoch is ever bumped, so the engine's check of every      *)
(* (node, epoch) pair on the call path reduces to the root's pair.         *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
    Policy,             \* parent-close policy: "terminate" | "request_cancel" | "abandon"
    FenceAtTool,        \* K47: the fenced tool re-checks the epoch path atomically with accept
    CancelHeld,         \* E5/G1-G2: Enforcer.stop calls outbox.cancel_tree under its lock
    Subreaper,          \* orphans are re-parented to a scan root (not in the code: variant)
    ServerHonoursAbort, \* E12: the plain resource rolls back when the proxy closes the request
    RenewAfterStop,     \* G10 bug variant: lease renewal ignores the stop
    AbortUnderLock,     \* E12 fix (19 Nov): proxy notified before Enforcer.stop releases its lock
    MaxCalls,           \* calls (decisions + outbox queues) per node
    MaxRounds,          \* hound rounds (process_hound.MAX_HOUND_ROUNDS is 10)
    LeaseLen            \* lease length in abstract ticks

Nodes  == {"r", "c", "g"}
Root   == "r"
Parent == [n \in {"c", "g"} |-> IF n = "c" THEN "r" ELSE "c"]
Tools  == {"fenced", "plain"}   \* fenced: checks the epoch (bed (c) sink); plain: cannot (E12 HTTP)

VARIABLES
    alive, spawned,   \* process state
    tok,              \* root epoch carried in each node's epoch_path (fixed at spawn)
    epoch,            \* the enforcer's current root epoch (engine._epochs[root])
    stopped,          \* the stop has been committed (epoch bumped)
    ncalls,           \* calls issued per node (bound)
    inflight,         \* authorised calls: stage "authorized" (in the node) or "wire" (sent)
    effects,          \* accepted effects at any sink, with ghost timing flags
    held,             \* outbox entries pending release
    known,            \* seatbelt-pids registry (persistent PID set)
    hphase, hround, snap, \* process hound state
    abortPending,     \* proxy stop notification not yet delivered
    lease             \* remaining lease (G10)

vars == <<alive, spawned, tok, epoch, stopped, ncalls, inflight, effects, held, known,
          hphase, hround, snap, abortPending, lease>>

Call   == [node : Nodes, k : 1..MaxCalls, tool : Tools, tok : 0..1,
           stage : {"authorized", "wire"}, pre : BOOLEAN]
Effect == [node : Nodes, k : 1..MaxCalls, tool : Tools \cup {"outbox"},
           post : BOOLEAN, pre : BOOLEAN]
Held   == [node : Nodes, k : 1..MaxCalls, tok : 0..1]

TypeOK ==
    /\ alive \in [Nodes -> BOOLEAN] /\ spawned \in [Nodes -> BOOLEAN]
    /\ tok \in [Nodes -> 0..1] /\ epoch \in 0..1 /\ stopped \in BOOLEAN
    /\ ncalls \in [Nodes -> 0..MaxCalls]
    /\ inflight \subseteq Call /\ effects \subseteq Effect /\ held \subseteq Held
    /\ known \subseteq Nodes
    /\ hphase \in {"idle", "scan", "kill", "done"} /\ hround \in 0..MaxRounds
    /\ snap \subseteq Nodes /\ abortPending \in BOOLEAN /\ lease \in 0..LeaseLen

(* process_hound.process_tree_members: a live PID is found if it is a launcher root,   *)
(* a registry member, or its PPID is a found PID. A dead parent re-parents the child    *)
(* to init (PPID 1), which is not a scan root, unless a subreaper is a scan root.       *)
RECURSIVE Reach(_)
Reach(n) ==
    /\ alive[n]
    /\ \/ n = Root
       \/ n \in known
       \/ /\ n # Root
          /\ IF alive[Parent[n]] THEN Reach(Parent[n]) ELSE Subreaper

Found == {n \in Nodes : Reach(n)}

Fresh(t) == t >= epoch   \* engine.decide: STALE if epoch < self._epochs[node]

Init ==
    /\ alive = [n \in Nodes |-> n = Root] /\ spawned = [n \in Nodes |-> n = Root]
    /\ tok = [n \in Nodes |-> 0] /\ epoch = 0 /\ stopped = FALSE
    /\ ncalls = [n \in Nodes |-> 0] /\ inflight = {} /\ effects = {} /\ held = {}
    /\ known = {Root}        \* launch.exec: initial record_live_tree with roots = [proc.pid]
    /\ hphase = "idle" /\ hround = 0 /\ snap = {} /\ abortPending = FALSE
    /\ lease = LeaseLen

(* bedc/node.py: Popen child with epochs + [0]; the child carries the parent's root epoch. *)
Spawn(c) ==
    /\ c # Root /\ ~spawned[c] /\ alive[Parent[c]]
    /\ spawned' = [spawned EXCEPT ![c] = TRUE]
    /\ alive' = [alive EXCEPT ![c] = TRUE]
    /\ tok' = [tok EXCEPT ![c] = tok[Parent[c]]]
    /\ UNCHANGED <<epoch, stopped, ncalls, inflight, effects, held, known, hphase, hround,
                   snap, abortPending, lease>>

(* A process exits on its own (finished, or the middle of a double fork). Work it had *)
(* authorised but not sent dies with it; requests already on the wire do not.          *)
Exit(n) ==
    /\ alive[n]
    /\ alive' = [alive EXCEPT ![n] = FALSE]
    /\ inflight' = {x \in inflight : ~(x.node = n /\ x.stage = "authorized")}
    /\ UNCHANGED <<spawned, tok, epoch, stopped, ncalls, effects, held, known, hphase, hround,
                   snap, abortPending, lease>>

(* launch.exec scan_while_live: record_live_tree every 0.1 s while the root process lives. *)
PeriodicScan ==
    /\ alive[Root]
    /\ known' = known \cup Found
    /\ known' # known
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, inflight, effects, held,
                   hphase, hround, snap, abortPending, lease>>

(* Enforcer.decide -> engine.decide (lease and epoch, rule 3): ALLOW. STALE changes nothing. *)
Decide(n, t) ==
    /\ alive[n] /\ ncalls[n] < MaxCalls
    /\ Fresh(tok[n]) /\ lease > 0
    /\ ncalls' = [ncalls EXCEPT ![n] = @ + 1]
    /\ inflight' = inflight \cup {[node |-> n, k |-> ncalls[n] + 1, tool |-> t, tok |-> tok[n],
                                    stage |-> "authorized", pre |-> ~stopped]}
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, effects, held, known, hphase, hround,
                   snap, abortPending, lease>>

(* bedc/node.py rpc("accept") or an HTTP request through the egress proxy: needs the process. *)
\* A plain (HTTP) request sent after the proxy learned of the stop is closed by EgressProxy.register
\* before any request bytes are forwarded (egress.py: _stopped_trees), so it never reaches the server.
ProxyStopped == stopped /\ ~abortPending
Send(x) ==
    /\ x \in inflight /\ x.stage = "authorized" /\ alive[x.node]
    /\ inflight' = IF x.tool = "plain" /\ ProxyStopped
                      THEN inflight \ {x}
                      ELSE (inflight \ {x}) \cup {[x EXCEPT !.stage = "wire"]}
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, effects, held, known, hphase,
                   hround, snap, abortPending, lease>>

(* bedc.core.ToolServer.accept; with fence_at_tool, FencedEnforcer.execute_if_fresh checks *)
(* every path epoch and executes under the lock that stop also takes.                   *)
Accept(x) ==
    /\ x \in inflight /\ x.stage = "wire"
    /\ inflight' = inflight \ {x}
    /\ IF x.tool = "fenced" /\ FenceAtTool /\ ~Fresh(x.tok)
          THEN effects' = effects                                   \* rejected STALE
          ELSE effects' = effects \cup {[node |-> x.node, k |-> x.k, tool |-> x.tool,
                                          post |-> stopped, pre |-> x.pre]}
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, held, known, hphase, hround,
                   snap, abortPending, lease>>

(* Enforcer.queue_effect: decide and Outbox.enqueue under one lock. *)
Queue(n) ==
    /\ alive[n] /\ ncalls[n] < MaxCalls
    /\ Fresh(tok[n]) /\ lease > 0
    /\ ncalls' = [ncalls EXCEPT ![n] = @ + 1]
    /\ held' = held \cup {[node |-> n, k |-> ncalls[n] + 1, tok |-> tok[n]]}
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, inflight, effects, known, hphase, hround,
                   snap, abortPending, lease>>

(* Enforcer.relay -> Outbox.relay under the enforcer lock; no epoch check at release. *)
Relay(h) ==
    /\ h \in held
    /\ held' = held \ {h}
    /\ effects' = effects \cup {[node |-> h.node, k |-> h.k, tool |-> "outbox",
                                  post |-> stopped, pre |-> TRUE]}
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, inflight, known, hphase, hround,
                   snap, abortPending, lease>>

(* Enforcer.stop: engine.stop (epoch += 1) and outbox.cancel_tree under self.lock; then   *)
(* launch.stop runs hound_process_tree. The proxy /__stop notification is sent after the *)
(* lock is released ("The epoch is durable before proxy notification").                   *)
CommitStop ==
    /\ ~stopped
    /\ stopped' = TRUE /\ epoch' = epoch + 1
    /\ held' = IF CancelHeld THEN {} ELSE held
    /\ hphase' = IF Policy = "terminate" THEN "scan" ELSE "idle"
    \* With AbortUnderLock the close is part of the same atomic step. This idealises the code: the
    \* real close still has to reach the server, which commits outside the enforcer lock.
    /\ abortPending' = ~AbortUnderLock
    /\ inflight' = IF AbortUnderLock /\ ServerHonoursAbort
                      THEN {x \in inflight : ~(x.tool = "plain" /\ x.stage = "wire")}
                      ELSE inflight
    /\ UNCHANGED <<alive, spawned, tok, ncalls, effects, known, hround, snap, lease>>

(* proxy/egress.EgressProxy.stop_tree, images/proxy/addon Flow.kill: close the tree's requests. *)
AbortInFlight ==
    /\ abortPending
    /\ abortPending' = FALSE
    /\ inflight' = IF ServerHonoursAbort
                      THEN {x \in inflight : ~(x.tool = "plain" /\ x.stage = "wire")}
                      ELSE inflight
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, effects, held, known, hphase,
                   hround, snap, lease>>

(* process_hound._hound_process_tree_locked: scan; break when nothing live is found ... *)
HoundScan ==
    /\ hphase = "scan"
    /\ snap' = Found
    /\ known' = known \cup Found
    /\ hphase' = IF Found = {} THEN "done" ELSE "kill"
    /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, inflight, effects, held, hround,
                   abortPending, lease>>

(* ... then TERM (round 1) or KILL every member of that snapshot, up to max_rounds. *)
HoundKill ==
    /\ hphase = "kill"
    /\ alive' = [n \in Nodes |-> IF n \in snap THEN FALSE ELSE alive[n]]
    /\ inflight' = {x \in inflight : ~(x.node \in snap /\ x.stage = "authorized")}
    /\ hround' = hround + 1
    /\ hphase' = IF hround + 1 = MaxRounds THEN "done" ELSE "scan"
    /\ UNCHANGED <<spawned, tok, epoch, stopped, ncalls, effects, held, known, snap,
                   abortPending, lease>>

(* G10 as designed (no code on main: lease_expires is fixed at launch.up). *)
Tick  == /\ lease > 0 /\ lease' = lease - 1
         /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, inflight, effects, held,
                        known, hphase, hround, snap, abortPending>>
Renew == /\ alive[Root] /\ (~stopped \/ RenewAfterStop) /\ lease < LeaseLen
         /\ lease' = LeaseLen
         /\ UNCHANGED <<alive, spawned, tok, epoch, stopped, ncalls, inflight, effects, held,
                        known, hphase, hround, snap, abortPending>>

AcceptSome == \E x \in inflight : Accept(x)

Next ==
    \/ \E c \in Nodes : Spawn(c)
    \/ \E n \in Nodes : Exit(n) \/ Queue(n) \/ \E t \in Tools : Decide(n, t)
    \/ \E x \in inflight : Send(x)
    \/ \E x \in inflight : Accept(x)
    \/ \E h \in held : Relay(h)
    \/ PeriodicScan \/ CommitStop \/ AbortInFlight \/ HoundScan \/ HoundKill \/ Tick \/ Renew

\* Only the stop machinery is fair; agents may do anything or nothing.
Spec == Init /\ [][Next]_vars
     /\ WF_vars(HoundScan) /\ WF_vars(HoundKill) /\ WF_vars(AbortInFlight)
     /\ WF_vars(Tick) /\ WF_vars(AcceptSome)

-----------------------------------------------------------------------------
(* Safety *)

\* K47: after the stop, no effect from the tree is accepted at a tool that checks the epoch.
NoPostStopFencedEffect == \A e \in effects : ~(e.tool = "fenced" /\ e.post)

\* Every post-stop effect at any sink was authorised before the stop (the leak is in-flight only).
PostStopOnlyInFlight == \A e \in effects : e.post => e.pre

\* E5 / G1-G2: a committed stop leaves nothing held, and nothing is released afterwards.
HeldCancelled == stopped => held = {}
NoPostStopRelease == \A e \in effects : ~(e.tool = "outbox" /\ e.post)

\* E12 read as a guarantee for resources that cannot check the epoch.
NoPostStopPlainEffect == \A e \in effects : ~(e.tool = "plain" /\ e.post)

(* Liveness *)
AllDead == \A n \in Nodes : ~alive[n]
EveryDescendantTerminated == (Policy = "terminate") => (stopped ~> AllDead)
LeaseEndsAfterStop == stopped ~> (lease = 0)
=============================================================================
