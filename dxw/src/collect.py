"""Analysis of offline JSON evidence only. No model or third-party Python packages required."""
from pathlib import Path
import json,random,csv,statistics as st,math,sys
A=Path(__file__).resolve().parent.parent;R=A/'results';T=A/'stats'
def get(p):return json.loads(p.read_text())
def dump(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def pct(a,b):return 100*(a/b-1)
def approx(a,b):
 assert len(a)==len(b)>0
 x=[pct(i,j) for i,j in zip(a,b)];n=len(x);ci=None
 if n>=2:
  rng=random.Random(6302)
  def draw():
   idx=rng.choices(range(n),k=n)
   return pct(sum(a[i]for i in idx),sum(b[i]for i in idx))
  y=sorted(draw()for i in range(20000));ci=[y[499],y[19499]]
 return dict(n=n,gain=pct(sum(a),sum(b)),median=st.median(x),wins=sum(v>0 for v in x),lo=min(x),hi=max(x),ci=ci)
def summary(lab):
 paths=sorted(R.glob(lab+'*S.json'))
 if not paths:return
 samples=[];rows=[];partials=[];controls=[];allorders=[];extras=[];schedule=['SD','DS','DS','SD','DS','SD']
 for p in paths:
  name=p.stem[:-1]
  if not (R/(name+'D.json')).is_file():continue
  keys='SDAF' if lab=='control'else 'SD'
  if not all((R/(name+k+'.json')).exists()for k in keys):continue
  v={k:get(R/(name+k+'.json'))for k in keys}
  num=int(name[len(lab):] or '0')
  order=dict(reverse='DS',long='SD',short=schedule[num%6],extended=schedule[num%6],cold=['DS','SD','SD','DS'][num%4],control=['SAFD','DFAS','FDAS','ASDF'][num%4])[lab]
  n=v['S']['steps']
  assert all(o['prompt']==v['S']['prompt']and o['steps']==n and o['threads']==8 and o['context']==4096 and len(o['seq'])==n+1 for o in v.values())
  for k,o in v.items():
   assert k==o['arm']and (o['cold']==(lab=='cold'))
   for i,(x,y) in enumerate(zip(o['seq'],v['S']['seq'],strict=True)):
    assert (x['id'],x['sha'])==(y['id'],y['sha'])and len(x['sha'])==64 and x['s']>0 and x['swap']==0
    if i:assert x['dx']==(0 if k=='S' else 253)
  stop=next((i for i,x in enumerate(v['S']['seq'])if x['id']in [151643,151645]),None)
  z=dict(pair=name,order=order,n=n,checked=n+1,prompt=len(v['S']['prompt']),stop=stop)
  for k,o in v.items():
   seq=o['seq'];gen=seq[1:];s=sum(a['s'] for a in gen)
   met=dict(s=s,tps=n/s,mib=max(a['hwm'] for a in seq)/1024,prefill=seq[0]['s'],start=o['startup_s'],first=o['first_s'],wall=o['decode_wall'],read=sum(a['disk']for a in gen),cold_read=o['ready']['read']/o['modelbytes'],until_eos=sum(a['s']for a in gen[:stop]))
   z.update({k+'_'+u:x for u,x in met.items()})
  z.update(gain=pct(z['S_s'],z['D_s']),ram_pct=-pct(z['D_mib'],z['S_mib']))
  samples.append(z);allorders.append(order)
  if n>=256:
   for i in range(0,n,256):
    dt=[sum(x['s'] for x in v[k]['seq'][i+1:i+257])for k in 'SD']
    partials.append(dict(pair=name,start=i+1,end=min(i+256,n),stock=256/dt[0],dx=256/dt[1],gain=pct(*dt)))
 if not samples:return
 def writecsv(p,ls):
  with p.open('w',newline='')as f:
   out=csv.DictWriter(f,fieldnames=list(ls[0]));out.writeheader();out.writerows(ls)
 writecsv(T/(lab+'.csv'),samples)
 if partials:writecsv(T/(lab+'-segments.csv'),partials)
 def seq(u):return [v[u] for v in samples]
 def tot(u):return sum(seq(u))
 o={'S_tps':tot('n')/tot('S_s'),'D_tps':tot('n')/tot('D_s'),'decode':approx(seq('S_s'),seq('D_s')),'wall_gain':pct(tot('S_wall'),tot('D_wall')),'pairs':len(samples),'steps':tot('n'),'checks':tot('checked'),'extra_read':tot('S_read')+tot('D_read'),'S_gib':st.mean(seq('S_mib'))/1024,'D_gib':st.mean(seq('D_mib'))/1024,'save_pct':-pct(tot('D_mib'),tot('S_mib')),'S_prefill':st.mean(seq('S_prefill')),'D_prefill':st.mean(seq('D_prefill')),'eos':seq('stop'),'times_target':sum(r['gain']>=25 for r in samples)}
 if lab in ['long','reverse','extended']:
  steps=sum(r['stop'] if r['stop'] is not None else r['n'] for r in samples)
  if steps:
   o['natural']=dict(steps=steps,S_tps=steps/tot('S_until_eos'),D_tps=steps/tot('D_until_eos'),gain=pct(tot('S_until_eos'),tot('D_until_eos')))
 if lab=='cold':
  o.update(first_pct=pct(tot('D_first'),tot('S_first')),S_first=st.mean(seq('S_first')),D_first=st.mean(seq('D_first')),min_read=min(seq('D_cold_read')+seq('S_cold_read')))
 if lab=='control':
  for k in 'AF':
   o[k+'_tps']=tot('n')/tot(k+'_s');o['D_vs_'+k]=approx(seq(k+'_s'),seq('D_s'))
 if lab in ['short','extended']:
  for order in ['SD','DS']:
   r=[t for t in samples if t['order']==order]
   if r:o[order]=pct(sum(t['S_s'] for t in r),sum(t['D_s'] for t in r))
 print(lab,o['pairs'],round(o['S_tps'],4),round(o['D_tps'],4),o['decode'])
 return o
def layers(k):
 p=R/(k+'.csv')
 if not p.exists():return
 rows=list(csv.DictReader(p.open()));assert len(rows)==30 and all(x['matched']=='1'for x in rows)
 def vals(key):return [float(r[key])for r in rows]
 n=int(rows[0]['weights']);b=int(rows[0]['bytes'])
 bf,dx,fix=[vals(z+'_ms') for z in ('bf','dx','fixed')]
 out=dict(weights=n,bytes=b,bpw=b*8/n,bf=st.mean(bf),dx=st.mean(dx),fixed=st.mean(fix),vs_bf=approx(bf,dx),vs_fixed=approx(fix,dx))
 print(k,round(out['bpw'],5),round(out['vs_bf']['gain'],3))
 return out
if __name__=='__main__':
 t={k:s for k in ('long','reverse','short','cold','control','extended')if (s:=summary(k))}
 t['layers']={k:s for k in ('q7','q8','q14','llama','gemma')if (s:=layers(k))}
 dump(T/'analysis.json',t)
