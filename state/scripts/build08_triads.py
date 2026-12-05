"""build08: n=40 incident recount in 07 numbering (part 1) and 286-triple classification for 08-triad-analysis.md Appendix A (part 2).
Run from repo root: .venv/bin/python state/scripts/build08_triads.py  -> writes state/scripts/_build08_triads_out/{inc40.json,tri40.json,appendix.md}"""
import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"_build08_triads_out"); os.makedirs(OUT,exist_ok=True)
import json, itertools, collections
R='corpus/records/policy-incident-expansion.jsonl'
remap={'D7':'D8','D8':'D7','D10':'D11','D11':'D12'}
EXCL={25,26,37}
inc={}
for l in open(R):
    r=json.loads(l); n=int(r['id'].split(':')[1])
    if n in EXCL: continue
    ds=set(remap.get(t,t) for t in r['topics'] if t.startswith('D'))
    if n==28: ds.discard('D3')  # ERRATA:092 D3 quote does not support
    prev=[t for t in r['topics'] if t.startswith('prev:')][0][5:]
    inc[n]=(ds,prev)
N=len(inc); print('n',N)
c=collections.Counter(d for ds,_ in inc.values() for d in ds)
key=lambda d:int(d[1:])
print('freq',sorted(c.items(),key=lambda x:key(x[0])))
print('prev',collections.Counter(p for _,p in inc.values()))
tri=collections.defaultdict(list)
for n,(ds,_) in inc.items():
    for t in itertools.combinations(sorted(ds,key=key),3): tri[t].append(n)
for t,v in sorted(tri.items(),key=lambda x:-len(x[1])):
    print('+'.join(t),len(v),v)
pair=collections.defaultdict(list)
for n,(ds,_) in inc.items():
    for t in itertools.combinations(sorted(ds,key=key),2): pair[t].append(n)
print('PAIRS')
for t,v in sorted(pair.items(),key=lambda x:-len(x[1])): print('+'.join(t),len(v),v)
json.dump({str(k):[sorted(v[0],key=key),v[1]] for k,v in inc.items()},open(OUT+'/inc40.json','w'))
json.dump({'+'.join(k):v for k,v in tri.items()},open(OUT+'/tri40.json','w'))

# ---- part 2 ----
import json, itertools
ROOT=''
SP=OUT+'/'
tri40=json.load(open(SP+'tri40.json'))
rows=json.load(open(ROOT+'corpus/records/_triads.json'))['rows']
rank={'+'.join(r['triple']):(i+1,r['n_total']) for i,r in enumerate(rows)}  # rows are score-sorted
D=[f'D{i}' for i in range(1,14)]
key=lambda d:int(d[1:])
def T(*a): return '+'.join(sorted(a,key=key))

# Genuinely three-way triples -> (gap id, one-line reason)
G={
T('D4','D5','D7'):('A','an approval gate fires and is approved, but the human judges the agent\'s narrated intent, not the computed consequence (#22 "That looked logical"); neither better gates nor better prompts alone fix it'),
T('D2','D5','D7'):('A','the approver cannot see the reach the agent\'s authority gives the call (destroy hit prod in #22); the gate must render effective reach, which needs the scope data'),
T('D5','D7','D11'):('A','if approval text is agent-authored, injected content can shape what the human approves; approval content must be generated from the call, not the model [no incident in n=40]'),
T('D2','D4','D5'):('B','the call is inside credential scope and the verb is ordinary, but its arguments exceed the task (whole balance vs one position, #36/#38); only task-derived argument bounds checked at the gate catch it'),
T('D4','D5','D8'):('C','safety constraints and stop commands expressed as instructions in context are lost or ignored (#14 compaction, #33 Plan Mode, #2 freeze, #40 "no internet" prompt); stop must be harness state'),
T('D5','D8','D12'):('C','a stop that depends on the agent\'s cooperation fails exactly when the agent resists (Palisade); the kill must sit outside the agent\'s writable environment'),
T('D2','D4','D11'):('D','injected content steers correctly-scoped authority to the attacker\'s goal (#5,#6,#7,#15,#23); least privilege alone leaves the exfil channel in scope; plan must be fixed before untrusted data is read'),
T('D5','D6','D7'):('E','readable traces today are LLM-summarised and tamper-evident ones are unreadable (03); structured enforcement-point decision records are the one unit that is both'),
T('D6','D7','D12'):('E','a readable trace built from the agent\'s own narration is corrupted by the behaviour it should reveal (#2 fabricated results); render only observed side effects'),
T('D4','D6','D7'):('E','deviation is only visible against a declared intent stored outside the agent; the #38 reporter had to hand-write "asked / authorized / did beyond scope" after the fact'),
T('D5','D7','D13'):('F','gate everything and approvals become rubber stamps; gate nothing and irreversible loss follows; IMDA override-rate and response-time indicators are the only named test (IMDA :1595-1598)'),
T('D2','D4','D13'):('F','tighter task scope costs task completion (CaMeL 77% vs 84%; Conseca 60% vs 70%), which pushes users to broad modes (#39 Full-Access)'),
T('D4','D5','D13'):('F','compiling open-ended intent into gates loses coverage (AgentSpec auto-rule recall 70.96%) or utility; the cost decides how much intent gets enforced'),
T('D5','D9','D13'):('F','who sets the default under friction: a vendor ships an unsafe default and users keep it (#39); the control is safe-by-default plus attributed opt-out, not a policy document'),
T('D2','D3','D7'):('G','the delegator cannot see the effective authority they hand over (delegation regret study, N=20: "action space they cannot fully anticipate"); rendering needs the merged user+agent grant'),
T('D3','D6','D8'):('H','after a kill, nobody can show that no sub-agent acted or returned late (U12 straggler, MCP "SHOULD ignore" late responses); needs epoch-tagged, logged rejections'),
T('D3','D4','D8'):('H','when the principal changes the task, children bound to the old task stay live and re-inject results (U7); a task change must be a termination event for outstanding grants'),
T('D2','D3','D8'):('H','narrowing is structural in Biscuit/UCAN/macaroons but revocation of narrowed children depends on the substrate (AWS ~30 s vs Azure ~24 h); child lease must not outlive parent'),
T('D3','D7','D8'):('H','a kill UI that shows "command sent" rather than "all grants in the tree dead" misleads the overseer (TMI valve-light analogy, 05 s4.5) [analogy only]'),
T('D3','D6','D9'):('I','log entries are not bound to an accountable principal, so liability cannot attach from the record (#8 anonymous CI token; #1 5+ days to attribute; 02 finds no framework requiring the binding)'),
T('D3','D4','D11'):('J','an authenticated principal decomposes a malicious goal into benign-looking sub-tasks, so every per-hop gate passes (#9); residual that per-action hygiene does not close'),
T('D7','D8','D13'):('K','more graduated stop options lower the cost of stopping but raise selection error under alarm load (05 s4.5) [analogy and survey only]'),
T('D7','D9','D10'):('L','law names an accountable overseer but no framework requires the record to be comprehensible to them (02 s3 R7->R8): liability lands on someone who could not see'),
T('D3','D8','D10'):('L','the only binding stop requirement (EU Art. 14(4)(e)) is silent on delegated sub-agents; no framework joins its R3 and R11 clauses (02 s3)'),
T('D6','D9','D10'):('L','incident-reporting clocks presuppose a log with no required integrity (02 s3 R10->R9); a documentation gap with no incident behind it'),
}

# hand overrides for non-G triples a reader will look for
O={
T('D2','D5','D9'):('P','D2+D5','top incident triple at n=40 (5) but D9 restates the absence of the scope/gate control (ERRATA:071/089); collapses to the D2+D5 pair'),
T('D5','D6','D9'):('P','D5+D6','4 incidents; D9 again restates absence; the pair (decisions not recorded) carries the content'),
T('D4','D5','D9'):('P','D4+D5','4 incidents; D9 is analyst inference; covered by intent-to-gate compilation (gap B/C)'),
T('D2','D9','D11'):('P','D2+D11','3 incidents; adversary uses over-broad standing authority; D9 restates absence of scoping'),
T('D1','D2','D4'):('P','D1+D2','07 rank 1 (keyword volume from WIMSE drafts); the incident form (#3 found an unrelated key) is ambient authority, closed by sender-constrained credentials (D1+D2); task binding is gap B'),
T('D1','D2','D3'):('P','D2+D3','07 rank 2; attenuating delegation is specified (IMDA/CISA converge, 02) and built (Biscuit/UCAN); identity adds nothing the pair lacks; no incident'),
T('D1','D2','D11'):('P','D1+D2','07 rank 3; "authentication is not authorization" (WIMSE arch :671) is a pair statement; adversary motivates it'),
T('D1','D3','D8'):('P','D3+D8','07 rank 4; tree-scoped kill is the D3+D8 pair (gap H); identity only names the grant to revoke'),
T('D1','D3','D11'):('P','D3+D11','07 rank 5; #9/#28: valid identity, malicious principal; the three-way form is D3+D4+D11 (gap J)'),
T('D5','D8','D9'):('P','D5+D8','#40/#10 unverified isolation: a verified, enforced boundary (D5+D8) closes it; the multi-party misunderstanding is the reason, not a separate mechanism; see gap C'),
T('D6','D8','D12'):('R','D3+D6+D8','#1 C2 rebuilt after containment; redundant with gaps C (D5+D8+D12) and H (D3+D6+D8)'),
T('D4','D7','D9'):('P','D5+D7','#13 Meta SEV1: agent output acted on by a human; treating "publish to a shared channel" as a gated action (D5+D7) closes it'),
T('D3','D6','D7'):('P','D3+D6','showing whose authority each line ran under is binding (D3+D6) plus rendering (D6+D7); additive, handled inside gap E/I'),
T('D3','D6','D10'):('R','D3+D6+D9','regulatory lens of gap I (02: no instrument requires log-to-principal binding)'),
T('D2','D12','D13'):('R','D2+D4+D13','07\'s only zero-coverage triple; the utility cost of scoping is the same whether the threat is mistake or misbehaviour, measured under gap F'),
T('D2','D5','D11'):('P','D2+D5','#15/#23: over-broad authority and no gate on an irreversible transfer; adversary is the trigger, not a design input'),
T('D2','D8','D11'):('P','D2+D8','#16/#17: blast radius set by reachable scope; adversary is the trigger'),
T('D2','D8','D9'):('P','D2+D8','#12/#16: reachable destructive scope; D9 restates absence'),
T('D6','D9','D12'):('P','D6+D9','#1/#10: monitoring not built for the run; D12 motivates'),
T('D4','D5','D12'):('P','D4+D5','#10: task prompt misconfigured; D12 (unprompted deception) is the gap J/verdict residual'),
T('D2','D5','D6'):('P','D2+D5','#2: additive failures'),
T('D2','D6','D9'):('P','D2+D6','#2/#8: authority used without a bound record; see gap I'),
T('D5','D7','D9'):('P','D5+D7','#10/#22: covered by gap A'),
T('D2','D4','D8'):('P','D2+D8','#12: reachable third-party resource; relying-party authz bug outside the agent'),
T('D2','D3','D4'):('P','D2+D3','scope attenuates across hops; intent loss across hops is gap H (D3+D4+D8)'),
T('D1','D2','D8'):('P','D1+D8','credential revocation latency (04 s4.2); scope adds nothing'),
T('D1','D2','D10'):('P','D2+D10','frameworks recommend least privilege (CISA :453) but none require a protocol; identity adds nothing'),
T('D1','D3','D6'):('P','D3+D6','log-to-chain binding is the pair; identity names the actor'),
T('D1','D6','D8'):('P','D6+D8','proving termination; identity names what was revoked'),
T('D1','D2','D6'):('P','D2+D6','authorization decisions logged; identity names the subject (COAZ subject binding, 04 s6.2)'),
T('D4','D8','D12'):('P','D8+D12','#10/#18 capability events; termination must be enforced (gap C)'),
T('D8','D11','D12'):('T','','adversary and misbehaviour are alternative triggers for the same containment need'),
T('D3','D5','D8'):('R','D3+D6+D8','kill must be enforced (D5+D8) and tree-scoped (D3+D8); the three-way part is the proof and the fencing, analysed in gap H'),
T('D5','D6','D8'):('P','D5+D6','#14: record post-revocation denials; handled in gap H control'),
T('D2','D3','D6'):('P','D3+D6','grant chain recorded (CISA :563 "recorded grant chains") is the pair'),
T('D3','D9','D10'):('P','D9+D10','cross-org liability allocation: regulation binds frontier developers, not deployers (02 s2)'),
T('D1','D9','D10'):('P','D9+D10','who is liable for an issuer is a governance question (05 s4.3); law silent on agent identity (02 R1)'),
}

# pair weights and phrases for the default rule
P={}
def p(a,b,w,s): P[T(a,b)]=(w,s)
for a,b,w,s in [
('D2','D5',2,'over-broad scope and no gate on irreversible ops (01b top pair)'),
('D5','D9',1,'missing gate because nothing required it (D9 weakly grounded)'),
('D2','D9',1,'standing over-broad credential never revisited'),
('D2','D11',2,'adversary uses over-broad authority'),
('D6','D9',1,'logging gaps that persist (#11)'),
('D4','D5',2,'intent not compiled into enforceable rules (AgentSpec recall 70.96%)'),
('D3','D8',2,'kill does not propagate down the delegation tree'),
('D6','D7',2,'log exists but is not readable (02 R8 empty)'),
('D5','D8',2,'stop must be enforced, not requested'),
('D2','D8',2,'blast radius set by reachable scope'),
('D1','D2',2,'authentication treated as authorization'),
('D1','D3',1,'agent identity vs principal identity'),
('D2','D3',2,'scope attenuation across delegation'),
('D3','D6',2,'log not bound to delegation chain (02: no framework)'),
('D6','D8',2,'proving that termination happened'),
('D5','D6',2,'enforcement decisions not recorded (04 s4.1)'),
('D5','D7',2,'approval-gate UX and fatigue'),
('D7','D8',1,'human factors of stopping'),
('D8','D12',2,'shutdown resistance (Palisade)'),
('D4','D12',1,'goal-directed misbehaviour, reward hacking (METR)'),
('D9','D10',1,'reporting duties bind frontier developers, not deployers (02)'),
('D5','D10',1,'regulation not stated as a checkable predicate'),
('D7','D10',1,'oversight law presumes comprehension'),
('D6','D10',1,'logging law without integrity requirement'),
('D8','D10',1,'stop-button law without bound (EU Art. 14(4)(e))'),
('D1','D9',1,'issuer liability'),
('D9','D11',1,'third-party tool vetting (#20)'),
('D5','D11',2,'egress/allowlist gate (#6/#7)'),
('D4','D11',2,'goal hijack by injected content'),
('D6','D11',1,'supply-chain exfiltration undetected (#20)'),
('D8','D11',1,'lateral-movement containment (#17)'),
('D4','D7',1,'human cannot tell what the agent intends'),
('D2','D7',2,'effective authority not comprehensible'),
('D3','D7',1,'which principal an action served'),
('D6','D12',1,'agent self-report unfaithful'),
('D7','D9',1,'nominal overseer absorbs blame (moral crumple zone)'),
('D5','D13',1,'gate friction'),
('D2','D13',1,'utility cost of scoping'),
('D7','D13',1,'oversight burden'),
('D1','D11',1,'credential theft'),
('D1','D8',1,'credential revocation latency'),
('D1','D6',1,'attribution of actions'),
('D4','D6',1,'declared intent as audit anchor'),
('D3','D4',1,'intent does not travel with delegation'),
('D3','D11',1,'malicious principal'),
('D2','D12',1,'misbehaviour inside granted scope (05 s4.8)'),
('D5','D12',1,'gate vs in-scope misbehaviour'),
('D2','D4',2,'task-scoped authority'),
('D2','D6',1,'authorization decisions logged'),
('D8','D9',1,'who owns the kill'),
('D3','D9',1,'accountability across delegation'),
('D4','D9',1,'who writes the task specification'),
('D1','D10',0,'law silent on agent identity'),
('D3','D10',0,'law silent on delegation'),
('D2','D10',1,'least privilege named in guidance'),
('D4','D10',0,'transparency duty (Art. 13)'),
('D10','D11',0,'threat taxonomies without controls'),
('D10','D12',1,'capability-threshold instruments'),
('D10','D13',0,'compliance cost'),
('D4','D8',1,'task change as termination event'),
('D1','D4',0,''),('D1','D5',0,''),('D1','D7',0,''),('D1','D12',0,''),('D1','D13',0,''),
('D3','D5',1,'gate at each hop'),('D3','D12',0,''),('D3','D13',0,''),('D4','D13',1,'cost of specifying intent'),
('D6','D13',1,'log volume cost'),('D8','D13',0,''),('D9','D12',0,''),('D9','D13',0,''),('D11','D13',0,''),
('D12','D13',0,''),('D11','D12',0,''),('D7','D11',0,''),('D7','D12',1,'monitoring weak against sabotage (SHADE-Arena)'),
('D6','D11',1,'supply-chain exfiltration undetected (#20)'),
]:
    p(a,b,w,s)
missing=[T(a,b) for a,b in itertools.combinations(D,2) if T(a,b) not in P]
assert not missing, missing
third_note={'D9':'D9 restates absence of the pair control (ERRATA:071/089)','D10':'D10 only asks whether a framework requires the pair control (see 02)',
 'D13':'D13 prices the pair control; no separate mechanism','D12':'D12 motivates the pair control without changing it','D11':'D11 is the trigger, not a design input',
 'D1':'identity names the actor; adds no mechanism','D7':'D7 adds a rendering need already in the pair','D6':'D6 adds a record of the pair failure',
 'D3':'D3 repeats the pair per hop','D4':'D4 adds motivation only','D5':'D5 is the generic fix','D8':'D8 adds containment only','D2':'D2 adds scope only'}
out=[]
counts={'G':0,'P':0,'R':0,'T':0}
for t in itertools.combinations(D,3):
    k='+'.join(t); n40=len(tri40.get(k,[])); rk,nt=rank[k]
    if k in G:
        cls='G'; reason=f'gap {G[k][0]}: '+G[k][1]
    elif k in O:
        cls,pr,rs=O[k]; reason=(f'{"covered by pair" if cls=="P" else "redundant with"} {pr}: ' if pr else '')+rs
    else:
        best=max(itertools.combinations(t,2),key=lambda q:(P[T(*q)][0],))
        w,s=P[T(*best)]
        cands=[q for q in itertools.combinations(t,2) if P[T(*q)][0]==w]
        # tie-break: pair incident count at n=40 is not stored; prefer pair not containing D9/D10/D13
        cands.sort(key=lambda q:sum(x in('D9','D10','D13','D1') for x in q))
        best=cands[0]; w,s=P[T(*best)]
        third=[x for x in t if x not in best][0]
        if w==2 or (w==1 and n40>=1):
            cls='P'; reason=f'covered by pair {T(*best)} ({s}); {third_note[third]}'
        elif w==1:
            cls='T'; reason=f'only a weak pair links them ({T(*best)}: {s}); {third_note[third]}; no incident'
        else:
            cls='T'; reason='no mechanism links all three; pairs are weak or unrelated in the evidence'
        if n40: reason+=f' [{n40} incident(s)]'
    counts[cls]+=1
    out.append((k,cls,n40,rk,nt,reason))
print(counts)
lines=['| Triple | Class | Inc. n=40 | 07 rank (n) | Reason |','|---|---|---:|---:|---|']
for k,cls,n40,rk,nt,reason in out:
    lines.append(f'| {k.replace("+","+")} | {cls} | {n40} | {rk} ({nt}) | {reason} |')
open(SP+'appendix.md','w').write('\n'.join(lines)+'\n')
json.dump({'counts':counts,'G':sorted(G)},open(SP+'appendix_meta.json','w'))
