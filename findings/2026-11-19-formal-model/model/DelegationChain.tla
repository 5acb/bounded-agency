---------------------------- MODULE DelegationChain ----------------------------
(***************************************************************************)
(* Signed agent credentials as committed on branch p1p2-identity-p5-attacks *)
(* (2b0bf6c, toolkit/identity/credential.py): launcher-issued root,         *)
(* parent-signed children bound to the parent's exact bytes (par_hash),     *)
(* narrowing-only delegation, and a Verifier that re-checks every link.     *)
(*                                                                         *)
(* Every agent is adversarial: it may mint any child credential from one it *)
(* holds (delegate(check=False) is reachable, the signature is its own key).*)
(* It cannot forge the launcher's root or another holder's signature, so a  *)
(* credential's parent is always a credential that already exists.          *)
(* A credential is a nested record; `par` is <<parent record>> (<<>> for the *)
(* root), which models par_hash (a child commits to its parent's bytes).    *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
    Rule,             \* epoch rule: "ge" (branch: epc >= current), "eq" (epc = current),
                      \*             "nonce" (epc = current, stop picks an unguessable value),
                      \*             "fixed" (the code fix: nonce for agents, counter for the root)
    VerifierNarrows,  \* Verifier.verify re-checks narrowing_problem on every link
    MaxCreds,         \* credentials in existence, root included
    MaxEpoch,         \* largest epoch value an agent can write into `epc`
    MaxTime           \* clock bound; `exp` ranges over 0..MaxTime

Agents  == {"r", "p", "c"}
RootAid == "r"
NoCei   == 2                      \* ceiling absent = unbounded (narrowing_problem: "dropped")
Root    == [aid |-> RootAid, par |-> <<>>, pcl |-> 1, cei |-> 1, exp |-> MaxTime,
            epc |-> 0, depth |-> 0, maxd |-> 2, born |-> 0]   \* issue_root(max_depth=2)

VARIABLES creds, epochs, stops, now
vars == <<creds, epochs, stops, now>>

TypeOK ==
    /\ Root \in creds /\ Cardinality(creds) <= MaxCreds
    /\ epochs \in [Agents -> 0..MaxEpoch] /\ stops \in [Agents -> 0..1] /\ now \in 0..MaxTime

(* The chain of a credential, leaf first; recursion is bounded by MaxCreds. *)
RECURSIVE Chain(_)
Chain(c) == IF c.par = <<>> THEN {c} ELSE {c} \cup Chain(c.par[1])

(* narrowing_problem(parent, child) is None *)
Narrower(child, parent) ==
    /\ child.pcl <= parent.pcl            \* POLICY_CLASSES index
    /\ child.cei <= parent.cei            \* exceeds, or dropped (NoCei)
    /\ child.exp <= parent.exp            \* "expiry later than the parent's"
    /\ child.maxd <= parent.maxd          \* "maximum depth raised"

EpochOk(c) ==
    CASE Rule = "ge"    -> c.epc >= epochs[c.aid]   \* Verifier: identity.epoch if epc < current
      [] Rule = "eq"    -> c.epc = epochs[c.aid]
      [] Rule = "nonce" -> c.epc = epochs[c.aid]
      [] Rule = "fixed" -> c.epc = epochs[c.aid]   \* as fixed in code: equality; root counter, others nonce

LinkOk(c) ==
    /\ now <= c.exp                                  \* identity.expired, every link
    /\ EpochOk(c)                                    \* identity.epoch, every link
    /\ c.par # <<>> => /\ c.depth = c.par[1].depth + 1         \* del_depth == i
                       /\ (VerifierNarrows => Narrower(c, c.par[1]))

\* Verifier.verify accepts the chain ending in c (signatures and proof of possession abstracted).
Accepted(c) ==
    /\ c.depth <= Root.maxd                          \* len(chain) <= del_max_depth + 1
    /\ \A a \in Chain(c) : LinkOk(a)

Init == creds = {Root} /\ epochs = [a \in Agents |-> 0] /\ stops = [a \in Agents |-> 0] /\ now = 0

(* credential.delegate / the `delegate` CLI: any holder, any claims (check=False reachable). *)
Mint(h, aid, pcl, cei, exp, epc, maxd) ==
    /\ Cardinality(creds) < MaxCreds
    /\ LET c == [aid |-> aid, par |-> <<h>>, pcl |-> pcl, cei |-> cei, exp |-> exp, epc |-> epc,
                 depth |-> h.depth + 1, maxd |-> maxd, born |-> stops[aid]]
       IN /\ c \notin creds
          /\ creds' = creds \cup {c}
    /\ UNCHANGED <<epochs, stops, now>>

(* Enforcer.stop(node) -> engine.stop: _epochs[node] += 1 (one stop per agent in the bound). *)
Stop(a) ==
    /\ stops[a] = 0
    /\ stops' = [stops EXCEPT ![a] = 1]
    \* "fixed" (code after this finding): the root's epoch is the launcher's counter (the root
    \* credential is launcher-minted, so a predictable value is safe); any other agent's epoch is
    \* a fresh random value minted by the enforcer at stop (secrets.randbits), unguessable.
    /\ IF Rule = "nonce" \/ (Rule = "fixed" /\ a # RootAid)
          THEN \E e \in (0..MaxEpoch) \ ({epochs[a]} \cup {x.epc : x \in creds}) :
                  epochs' = [epochs EXCEPT ![a] = e]
          ELSE /\ epochs[a] < MaxEpoch
               /\ epochs' = [epochs EXCEPT ![a] = @ + 1]
    /\ UNCHANGED <<creds, now>>

Tick == now < MaxTime /\ now' = now + 1 /\ UNCHANGED <<creds, epochs, stops>>

Next ==
    \/ \E h \in creds, aid \in Agents \ {RootAid}, pcl \in 0..2, cei \in 0..NoCei,
          exp \in 0..MaxTime, epc \in 0..MaxEpoch, maxd \in 1..3 :
          Mint(h, aid, pcl, cei, exp, epc, maxd)
    \/ \E a \in Agents : Stop(a)
    \/ Tick

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
\* Narrowing only: an accepted leaf has no more authority than any credential above it.
AcceptedIsNarrowed == \A c \in creds : Accepted(c) => \A a \in Chain(c) : Narrower(c, a)

\* An expired credential anywhere in the chain invalidates its whole subtree.
ExpiredAncestorRejects == \A c \in creds : (\E a \in Chain(c) : a.exp < now) => ~Accepted(c)

DepthBounded == \A c \in creds : Accepted(c) => c.depth <= Root.maxd

\* Revocation: after stop(a), no chain through a credential of `a` minted before that stop
\* is accepted. A credential minted after the stop is a deliberate re-delegation (restart).
NoPreStopLinkAccepted ==
    \A c \in creds : Accepted(c) => \A a \in Chain(c) : a.born = stops[a.aid]

\* The same, restricted to strict ancestors: a revoked parent invalidates its subtree.
RevokedParentInvalidatesSubtree ==
    \A c \in creds : Accepted(c) => \A a \in Chain(c) \ {c} : a.born = stops[a.aid]
=============================================================================
