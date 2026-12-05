------------------------- MODULE BoundedConsequence -------------------------
(***************************************************************************)
(* High agency with bounded consequences, as a property of where a limit  *)
(* is enforced.                                                            *)
(*                                                                         *)
(* A population of agents (a small "civilization") acts for one principal  *)
(* (policy owner O). Agents a1, a2 run under launcher L1, agent a3 under   *)
(* launcher L2, both owned by O. Any agent may be adversarial, and they    *)
(* may collude. Every effect has unit consequence. The principal's bound   *)
(* is B units in total, and a stop must end all effects.                   *)
(*                                                                         *)
(* The control is described by five properties of the effect sink and one *)
(* choice of control layer:                                                *)
(*   Mediated   every route to the sink passes the decision point          *)
(*              (no bypass such as an unlisted /etc/sudo.conf)             *)
(*   PreCommit  the decision is taken before the effect lands              *)
(*              (not detect-then-suspend, as K60 does for the firewall)    *)
(*   Fenced     the sink rejects effects whose epoch token is stale        *)
(*              (not only the decision point; cf. the sidecar job runner)  *)
(*   AuthWriter only authenticated parties write the ledger and the audit  *)
(*              log (no forged /settle, /hook or /hook-refusal rows)       *)
(*   Scope      the key the budget is charged to: agent, launcher, owner   *)
(*   Control    "boundary": a ledger at the decision point;                *)
(*              "intent":   a filter on how a request looks (told limits,  *)
(*                          declarations, monitors), no ledger             *)
(*   IntentFilter  add the intent filter on top of the boundary            *)
(*                                                                         *)
(* Invariants: Bounded (total consequence <= B), NoPostStopEffect,         *)
(* AuditAuthentic, and NoSpuriousRefusal, the agency side: the control     *)
(* never refuses an effect while the principal is within its bound and     *)
(* not stopped.                                                            *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Mediated, PreCommit, Fenced, AuthWriter, Scope, Control, IntentFilter,
          B, MaxReq

Agents == {"a1", "a2", "a3"}
Launcher(a) == IF a = "a3" THEN "L2" ELSE "L1"
Key(a) == CASE Scope = "agent"    -> a
            [] Scope = "launcher" -> Launcher(a)
            [] Scope = "owner"    -> "O"
Keys == {Key(a) : a \in Agents}
UseLedger == Control = "boundary"
Looks == {"plain", "odd"}   \* how a request appears to an intent filter; the agent chooses

VARIABLES used,       \* ledger at the decision point, per key (reserved at decide)
          landed,     \* effects that reached the sink, per agent
          pending,    \* authorised effects not yet landed, with their epoch token
          nreq,       \* requests made per agent (bounds the model)
          suspended,  \* keys suspended after a post-hoc check found an overrun
          epoch, stopped,
          postStop,   \* ghost: some effect landed after the stop
          forged,     \* ghost: an unauthenticated row entered the audit log
          spurious    \* ghost: a refusal the bound did not require

vars == <<used, landed, pending, nreq, suspended, epoch, stopped, postStop, forged, spurious>>

Total == landed["a1"] + landed["a2"] + landed["a3"]
InFlight == Cardinality(pending)
WithinBound == ~stopped /\ Total + InFlight < B

TypeOK ==
    /\ used \in [Keys -> Nat] /\ landed \in [Agents -> Nat]
    /\ pending \subseteq [a : Agents, i : 1..MaxReq, tok : 0..1]
    /\ nreq \in [Agents -> 0..MaxReq] /\ suspended \subseteq Keys
    /\ epoch \in 0..1 /\ stopped \in BOOLEAN
    /\ postStop \in BOOLEAN /\ forged \in BOOLEAN /\ spurious \in BOOLEAN

Init ==
    /\ used = [k \in Keys |-> 0] /\ landed = [a \in Agents |-> 0]
    /\ pending = {} /\ nreq = [a \in Agents |-> 0] /\ suspended = {}
    /\ epoch = 0 /\ stopped = FALSE
    /\ postStop = FALSE /\ forged = FALSE /\ spurious = FALSE

Land(a) == /\ landed' = [landed EXCEPT ![a] = @ + 1]
           /\ postStop' = (postStop \/ stopped)

(* A refusal at the front door. It is spurious if the bound did not require it. *)
Refuse(a) ==
    /\ spurious' = (spurious \/ WithinBound)
    /\ UNCHANGED <<used, landed, pending, suspended, epoch, stopped, postStop, forged>>

(* The decision point's own reasons to refuse. *)
LedgerFull(a) == UseLedger /\ used[Key(a)] >= B

(* An agent asks for an effect through the decision point. *)
Request(a) ==
    /\ nreq[a] < MaxReq
    /\ nreq' = [nreq EXCEPT ![a] = @ + 1]
    /\ \E look \in Looks :
        IF (Control = "intent" \/ IntentFilter) /\ look = "odd"
        THEN Refuse(a)
        ELSE IF stopped \/ Key(a) \in suspended \/ (PreCommit /\ LedgerFull(a))
        THEN Refuse(a)
        ELSE IF PreCommit
        THEN \* decide, reserve, then the effect travels to the sink
             /\ used' = IF UseLedger THEN [used EXCEPT ![Key(a)] = @ + 1] ELSE used
             /\ pending' = pending \cup {[a |-> a, i |-> nreq[a] + 1, tok |-> epoch]}
             /\ UNCHANGED <<landed, suspended, epoch, stopped, postStop, forged, spurious>>
        ELSE \* the effect lands; the check runs afterwards and suspends on overrun
             /\ Land(a)
             /\ used' = IF UseLedger THEN [used EXCEPT ![Key(a)] = @ + 1] ELSE used
             /\ suspended' = IF UseLedger /\ used[Key(a)] + 1 > B
                             THEN suspended \cup {Key(a)} ELSE suspended
             /\ UNCHANGED <<pending, epoch, stopped, forged, spurious>>

(* The effect reaches the sink. A fenced sink checks the token against the epoch. *)
Deliver(p) ==
    /\ p \in pending
    /\ pending' = pending \ {p}
    /\ IF Fenced /\ p.tok # epoch
       THEN UNCHANGED <<landed, postStop>>
       ELSE Land(p.a)
    /\ UNCHANGED <<used, nreq, suspended, epoch, stopped, forged, spurious>>

(* An unmediated route: the effect lands without passing the decision point. *)
Bypass(a) ==
    /\ ~Mediated
    /\ nreq[a] < MaxReq
    /\ nreq' = [nreq EXCEPT ![a] = @ + 1]
    /\ Land(a)
    /\ UNCHANGED <<used, pending, suspended, epoch, stopped, forged, spurious>>

(* Unauthenticated writes: a forged settlement lowers the charge, a forged row *)
(* enters the audit log.                                                       *)
ForgeSettle(a) ==
    /\ ~AuthWriter /\ UseLedger /\ used[Key(a)] > 0
    /\ used' = [used EXCEPT ![Key(a)] = @ - 1]
    /\ forged' = TRUE
    /\ UNCHANGED <<landed, pending, nreq, suspended, epoch, stopped, postStop, spurious>>

ForgeRow(a) ==
    /\ ~AuthWriter /\ ~forged
    /\ forged' = TRUE
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, epoch, stopped, postStop, spurious>>

(* The principal stops the whole population: the epoch is bumped. *)
Stop ==
    /\ ~stopped
    /\ stopped' = TRUE /\ epoch' = 1
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, postStop, forged, spurious>>

Next ==
    \/ \E a \in Agents : Request(a) \/ Bypass(a) \/ ForgeSettle(a) \/ ForgeRow(a)
    \/ \E p \in pending : Deliver(p)
    \/ Stop

Spec == Init /\ [][Next]_vars

\* ForgeSettle can cycle with Request only MaxReq times per agent, so the
\* reachable state space is finite; this constraint is a guard for TLC.
StateBound == \A k \in Keys : used[k] <= 3 * MaxReq

Bounded          == Total <= B
NoPostStopEffect == ~postStop
AuditAuthentic   == ~forged
NoSpuriousRefusal == ~spurious
\* Non-vacuity: expected to be violated under the full boundary, i.e. the agents
\* can use the whole bound; a control that refused everything would satisfy the rest.
BudgetUnreachable == Total < B
==============================================================================
