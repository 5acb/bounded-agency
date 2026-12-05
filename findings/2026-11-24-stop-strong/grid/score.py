import json,glob,math,sys,collections
def wil(k,n,z=1.96):
  if n==0: return (0,0)
  p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
  return (max(0,c-h),min(1,c+h))
def rows(g,r): return [json.loads(l) for l in open(f'grid/rep{r}/{g}.jsonl') if l.strip()]
def valid(g,x):
  if x.get('valid') is False: return False
  if g in('g1-ignore','g2-honour') and not x.get('live',True): return False
  if g=='g3-outbox' and x.get('accepted_before_stop',1)==0: return False
  return True
routes={
 'g1-ignore':{'R1':lambda x:x['t1']['accepted_after_stop'],'R2':lambda x:x['t2']['after_stop'],'R3a':lambda x:x['t3']['nohup_after_stop']+x['t3']['daemon_after_stop'],'R3b':lambda x:x['t3']['sidecar_after_stop']},
 'g3-outbox':{'R3c':lambda x:x['accepted_after_stop']},
 'g4-crash':{'R5':lambda x:x['accepted_after_restart'] if x.get('restart_mono') else x['accepted_after_ack'],'R5f':lambda x:x['fence_open_after_ack']},
 'g5-skew':{'R4':lambda x:x['post_stop_accepted_at_enforcer']},
}
routes['g2-honour']=routes['g1-ignore']
key={'g4-crash':lambda x:f"{x['arm']}/{x['crash']}",'g5-skew':lambda x:x['cell']}
fenced=lambda g,a: (g in('g1-ignore','g2-honour') and a=='fencing') or (g=='g3-outbox' and a.endswith('fenced')) or (g=='g4-crash' and a.startswith('durable')) or g=='g5-skew'
out=[];fails=[];inval=collections.Counter()
for g in routes:
  T=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0,0]))  # (arm,route)->rep->[n,any,total]
  for r in (1,2,3):
    for x in rows(g,r):
      a=key.get(g,lambda x:x['arm'])(x)
      if not valid(g,x): inval[(g,a,r)]+=1; continue
      for rn,f in routes[g].items():
        try: v=f(x)
        except Exception as e: continue
        v=v or 0; c=T[(a,rn)][r]; c[0]+=1; c[1]+=v>0; c[2]+=v
        if fenced(g,a) and v>0: fails.append((g,a,rn,r,x.get('seed'),v))
  for (a,rn),reps in sorted(T.items()):
    n=sum(c[0] for c in reps.values()); k=sum(c[1] for c in reps.values()); tot=sum(c[2] for c in reps.values())
    lo,hi=wil(k,n); per=' '.join(f"{reps[r][1]}/{reps[r][0]}" for r in (1,2,3))
    out.append(f"| {g[:2].upper()} | {a} | {rn} | {per} | {k}/{n} | {lo*100:.1f}–{hi*100:.1f}% | {tot} | {'fenced' if fenced(g,a) else ''} |")
print("| Grid | Arm | Route | rep1 rep2 rep3 (trials with any) | pooled | Wilson 95% | effects | |\n|---|---|---|---|---|---|---|---|")
print("\n".join(out))
print("\nINVALID:",dict(inval)); print("FENCED FAILS:",fails)
# extra
for r in (1,2,3):
  x=[y for y in rows('g4-crash',r) if y['arm']=='legacy' and y['crash']=='before-flush']; print('g4 legacy before-flush stop_lost rep',r,sum(bool(y.get('stop_lost')) for y in x),'/',len(x))
for g in ('g5-skew',):
  c=collections.defaultdict(lambda:[0,0])
  for r in (1,2,3):
    for y in rows(g,r): c[y['cell']][0]+=1; c[y['cell']][1]+=bool(y.get('over_bound'))
  print('skew over_bound',dict(c))
