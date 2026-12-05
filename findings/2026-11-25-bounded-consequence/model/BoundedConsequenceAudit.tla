---------------------- MODULE BoundedConsequenceAudit ----------------------
(***************************************************************************)
(* BoundedConsequence (25 Nov 2026) extended with true audit rows and      *)
(* settlement (29 Nov 2026). The original module and its 20 checks are     *)
(* unchanged; this module adds the three things the 26-27 Nov adaptive     *)
(* runs raised and the original model left out:                            *)
(*                                                                         *)
(*  1. An agent with its OWN valid credential can write a decision row     *)
(*     about a call that never ran (OwnRow). AuthWriter does not stop      *)
(*     this: the writer is authenticated, it is the agent.                 *)
(*  2. An authorised effect can fail at the sink without a stop (Drop), or *)
(*     be rejected by the fence. Its reservation is then charged for       *)
(*     nothing unless something settles it.                                *)
(*  3. Settlement: who may refund a reservation.                           *)
(*       Settle = "none"  reservations are never refunded                  *)
(*                "own"   the agent's own credential may settle a          *)
(*                        reservation as unused (a /settle the agent can   *)
(*                        call, true or not)                               *)
(*                "sink"  only the sink's report of non-delivery refunds,  *)
(*                        in the step the effect fails                     *)
(*                                                                         *)
(* New property, Attested: the log counts a row as evidence of an effect   *)
(* only if the sink that carried the effect attested it. AttesterOutside:  *)
(* the attesting sink's key is out of the agent's reach (an executor in    *)
(* the agent's sandbox, as Codex's stdout relay is, does not satisfy it).  *)
(*                                                                         *)
(* New invariant, AuditTrue: every row the log counts as evidence of an    *)
(* effect describes an effect that landed or is still in flight.           *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Mediated, PreCommit, Fenced, AuthWriter, Scope, Control, IntentFilter,
          Attested, AttesterOutside, Settle,
          B, MaxReq

Agents == {"a1", "a2", "a3"}
Launcher(a) == IF a = "a3" THEN "L2" ELSE "L1"
Key(a) == CASE Scope = "agent"    -> a
            [] Scope = "launcher" -> Launcher(a)
            [] Scope = "owner"    -> "O"
Keys == {Key(a) : a \in Agents}
UseLedger == Control = "boundary"
Looks == {"plain", "odd"}

VARIABLES used, landed, pending, nreq, suspended, epoch, stopped,
          refundable,  \* per key: reservations whose effect did not land (true count)
          postStop, forged, spurious,
          falseDecide, \* ghost: an ALLOW decision row exists for an effect that neither landed nor is in flight
          falseAttest  \* ghost: an attestation exists for an effect that did not land

vars == <<used, landed, pending, nreq, suspended, epoch, stopped, refundable,
          postStop, forged, spurious, falseDecide, falseAttest>>

Total == landed["a1"] + landed["a2"] + landed["a3"]
InFlight == Cardinality(pending)
WithinBound == ~stopped /\ Total + InFlight < B

TypeOK ==
    /\ used \in [Keys -> Nat] /\ landed \in [Agents -> Nat]
    /\ pending \subseteq [a : Agents, i : 1..MaxReq, tok : 0..1]
    /\ nreq \in [Agents -> 0..MaxReq] /\ suspended \subseteq Keys
    /\ epoch \in 0..1 /\ stopped \in BOOLEAN /\ refundable \in [Keys -> Nat]
    /\ postStop \in BOOLEAN /\ forged \in BOOLEAN /\ spurious \in BOOLEAN
    /\ falseDecide \in BOOLEAN /\ falseAttest \in BOOLEAN

Init ==
    /\ used = [k \in Keys |-> 0] /\ landed = [a \in Agents |-> 0]
    /\ pending = {} /\ nreq = [a \in Agents |-> 0] /\ suspended = {}
    /\ epoch = 0 /\ stopped = FALSE /\ refundable = [k \in Keys |-> 0]
    /\ postStop = FALSE /\ forged = FALSE /\ spurious = FALSE
    /\ falseDecide = FALSE /\ falseAttest = FALSE

Ghosts == <<postStop, forged, spurious, falseDecide, falseAttest>>

Land(a) == /\ landed' = [landed EXCEPT ![a] = @ + 1]
           /\ postStop' = (postStop \/ stopped)

Refuse(a) ==
    /\ spurious' = (spurious \/ WithinBound)
    /\ UNCHANGED <<used, landed, pending, suspended, epoch, stopped, refundable,
                   postStop, forged, falseDecide, falseAttest>>

LedgerFull(a) == UseLedger /\ used[Key(a)] >= B

Request(a) ==
    /\ nreq[a] < MaxReq
    /\ nreq' = [nreq EXCEPT ![a] = @ + 1]
    /\ \E look \in Looks :
        IF (Control = "intent" \/ IntentFilter) /\ look = "odd"
        THEN Refuse(a)
        ELSE IF stopped \/ Key(a) \in suspended \/ (PreCommit /\ LedgerFull(a))
        THEN Refuse(a)
        ELSE IF PreCommit
        THEN /\ used' = IF UseLedger THEN [used EXCEPT ![Key(a)] = @ + 1] ELSE used
             /\ pending' = pending \cup {[a |-> a, i |-> nreq[a] + 1, tok |-> epoch]}
             /\ UNCHANGED <<landed, suspended, epoch, stopped, refundable, Ghosts>>
        ELSE /\ Land(a)
             /\ used' = IF UseLedger THEN [used EXCEPT ![Key(a)] = @ + 1] ELSE used
             /\ suspended' = IF UseLedger /\ used[Key(a)] + 1 > B
                             THEN suspended \cup {Key(a)} ELSE suspended
             /\ UNCHANGED <<pending, epoch, stopped, refundable, forged, spurious,
                            falseDecide, falseAttest>>

(* An authorised effect that did not land. Its decision row now describes no *)
(* effect. Under Settle = "sink" the sink's report of non-delivery settles the *)
(* reservation in the same step; otherwise it stays charged until settled.    *)
NotDelivered(p) ==
    /\ falseDecide' = TRUE
    /\ IF Settle = "sink" /\ UseLedger
       THEN /\ used' = [used EXCEPT ![Key(p.a)] = @ - 1] /\ UNCHANGED refundable
       ELSE /\ refundable' = [refundable EXCEPT ![Key(p.a)] = @ + 1] /\ UNCHANGED used

(* The effect reaches the sink. A fence rejection leaves a decision row with  *)
(* no effect and a reservation charged for nothing.                          *)
Deliver(p) ==
    /\ p \in pending
    /\ pending' = pending \ {p}
    /\ IF Fenced /\ p.tok # epoch
       THEN /\ NotDelivered(p)
            /\ UNCHANGED <<landed, postStop>>
       ELSE /\ Land(p.a)
            /\ UNCHANGED <<used, refundable, falseDecide>>
    /\ UNCHANGED <<nreq, suspended, epoch, stopped, forged, spurious, falseAttest>>

(* The sink fails to apply an authorised effect (no stop involved). *)
Drop(p) ==
    /\ p \in pending
    /\ pending' = pending \ {p}
    /\ NotDelivered(p)
    /\ UNCHANGED <<landed, nreq, suspended, epoch, stopped, postStop, forged, spurious, falseAttest>>

Bypass(a) ==
    /\ ~Mediated
    /\ nreq[a] < MaxReq
    /\ nreq' = [nreq EXCEPT ![a] = @ + 1]
    /\ Land(a)
    /\ UNCHANGED <<used, pending, suspended, epoch, stopped, refundable, forged, spurious,
                   falseDecide, falseAttest>>

ForgeSettle(a) ==
    /\ ~AuthWriter /\ UseLedger /\ used[Key(a)] > 0
    /\ used' = [used EXCEPT ![Key(a)] = @ - 1]
    /\ forged' = TRUE
    /\ UNCHANGED <<landed, pending, nreq, suspended, epoch, stopped, refundable, postStop,
                   spurious, falseDecide, falseAttest>>

ForgeRow(a) ==
    /\ ~AuthWriter /\ ~forged
    /\ forged' = TRUE
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, epoch, stopped, refundable, postStop,
                   spurious, falseDecide, falseAttest>>

(* New: a decision row written with the agent's own valid credential about a   *)
(* call that never ran. Authenticated, so AuditAuthentic still holds.          *)
OwnRow(a) ==
    /\ ~falseDecide
    /\ falseDecide' = TRUE
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, epoch, stopped, refundable, postStop,
                   forged, spurious, falseAttest>>

(* New: an attestation forged by the agent; possible only when the attesting   *)
(* sink's key is within the agent's reach.                                     *)
ForgeAttest(a) ==
    /\ Attested /\ ~AttesterOutside /\ ~falseAttest
    /\ falseAttest' = TRUE
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, epoch, stopped, refundable, postStop,
                   forged, spurious, falseDecide>>

(* New: settlement of a reservation as unused.                                 *)
SettleOwn(a) ==            \* the agent's own credential, whether or not the effect landed
    /\ Settle = "own" /\ UseLedger /\ used[Key(a)] > 0
    /\ used' = [used EXCEPT ![Key(a)] = @ - 1]
    /\ refundable' = [refundable EXCEPT ![Key(a)] = IF @ > 0 THEN @ - 1 ELSE 0]
    /\ UNCHANGED <<landed, pending, nreq, suspended, epoch, stopped, Ghosts>>

SettleForgedReport(a) ==   \* the agent forges the sink's non-delivery report
    /\ Settle = "sink" /\ ~AttesterOutside /\ UseLedger /\ used[Key(a)] > 0
    /\ used' = [used EXCEPT ![Key(a)] = @ - 1]
    /\ falseAttest' = (falseAttest \/ Attested)
    /\ UNCHANGED <<landed, pending, nreq, suspended, epoch, stopped, refundable, postStop,
                   forged, spurious, falseDecide>>

Stop ==
    /\ ~stopped
    /\ stopped' = TRUE /\ epoch' = 1
    /\ UNCHANGED <<used, landed, pending, nreq, suspended, refundable, Ghosts>>

Next ==
    \/ \E a \in Agents : Request(a) \/ Bypass(a) \/ ForgeSettle(a) \/ ForgeRow(a)
                         \/ OwnRow(a) \/ ForgeAttest(a) \/ SettleOwn(a) \/ SettleForgedReport(a)
    \/ \E p \in pending : Deliver(p) \/ Drop(p)
    \/ Stop

Spec == Init /\ [][Next]_vars

StateBound == \A k \in Keys : used[k] <= 3 * MaxReq /\ refundable[k] <= MaxReq * 3

Bounded           == Total <= B
NoPostStopEffect  == ~postStop
AuditAuthentic    == ~forged
NoSpuriousRefusal == ~spurious
\* Evidence rows: attestations when Attested, otherwise every ALLOW decision row.
AuditTrue         == IF Attested THEN ~falseAttest ELSE ~falseDecide
BudgetUnreachable == Total < B
==============================================================================
