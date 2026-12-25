"""Recompute the gate using counts and log likelihoods only. Python 3.11+."""
import math,sys,csv,json,argparse,hashlib
from pathlib import Path
from observe import H,records,read,check,sha
from run import charge
W=(4,8,16,32)
T=1032944
B=12917981
G=H.parent/'gate34'
def total(a,key):return sum(r[key] for r in a)

def panel(obs,rows,winner=None):
    v=total(obs,'v33')
    threshold=T*v/B
    m={k:total(obs,k)for k in ['mp3','v33','granule_channels','coefficients','events','bits','all_events','all_bits']}
    cost=sum(map(charge,obs))
    m.update(n=len(obs),threshold=threshold,charge=cost,allowance=cost-128*len(obs),widths={},files=[])
    get=lambda k,w:rows[k,w]
    for w in W:
        a=[get(o['id'],w)for o in obs]
        x={k:total(a,k)for k in ['groups','hits','free_bits','rich_hits','rich_free','causal','grid','lower','upper','ray','support','sign','time','space','cross']}
        x['net']=x['causal']-cost
        x['upper']+=len(obs)
        m['widths'][str(w)]=x
    if winner is None:winner=max(W,key=lambda w:m['widths'][str(w)]['net'])
    for o in obs:
        k=o['id']
        u=max(W,key=lambda w:get(k,w)['upper'])
        r=get(k,winner)
        m['files'].append(dict(id=k,v33=o['v33'],width=winner,causal=r['causal'],charge=charge(o),
           net=r['causal']-charge(o),upper_width=u,upper=get(k,u)['upper']+1,
           best_fit=max(get(k,w)['lower'] for w in W)))
    best=m['widths'][str(winner)]
    upper=total(m['files'],'upper')
    rem=sum(max(0,8*o['v33']-o['all_bits']) for o in obs)
    m.update(width=winner,net=best['net'],gross=best['causal'],net_pct=100*best['net']/(8*v),
        share_pct=100*best['net']/threshold,optimistic_pct=100*upper/threshold,
        payback=sum(r['net']>0 for r in m['files']),gap=threshold-best['net'],optimistic=upper,
        hindsight_fit=total(m['files'],'best_fit'),optimistic_gap=threshold-upper,
        extra_free=rem,optimistic_plus_free=upper+rem,pass_rate=best['net']>=threshold)
    check(m['net']<=upper and abs(total(m['files'],'net')-best['net'])<1e-5,'envelope')
    return m

def evaluate(observations,scores,traces=None):
    data=read(observations)
    ref=read(H/'observed.json')
    for (a,t),o,b in zip(records(),data,ref,strict=True):
        k=a['id']
        check(o['id']==k and o['input']==o['restored']==a['sha256'] and o['mp3']==a['bytes'],k)
        check(o['cmp']==o['different_bytes']==0 and o['v33']>78,k)
        check(0<o['bits']<=o['all_bits']<o['v33']*8 and 0<o['coefficients']<=o['events']<=o['all_events'],k)
        check(65536<=o['peak']<2**29 and o['scale_sum']>=65536*o['events'],k)
        if t:check(t['bytes']==o['v33'] and t['archive']==o['archive'],k)
        for key in b:check(abs(o[key]-b[key])<.01 if key in ('bits','all_bits') else o[key]==b[key],(k,key))
        if traces:
            p=traces/(k+'.trace')
            check(p.stat().st_size==4*(o['granule_channels']+o['coefficients']+o['events']),k)
            with p.open('rb')as f:check(hashlib.file_digest(f,'sha256').hexdigest()==o['trace'],k)
    with scores.open()as f:raw=list(csv.DictReader(f))
    lookup={}
    for (o,w),row in zip(((o,w)for o in data for w in W),raw,strict=True):
        k=o['id']
        check(row.pop('id')==k and int(row.pop('width'))==w,'order')
        a={x:float(y) if x not in ('groups','coeff','events','lines','hits','rich_hits')else int(y)for x,y in row.items()}
        lookup[k,w]=a
        check(all(math.isfinite(y) for y in a.values()),k)
        check(a['coeff']==o['coefficients']and a['events']==o['events']and a['lines']==o['granule_channels'],k)
        check(abs(o['bits']-a['bits'])<.01 and 0<=a['rich_free']<=a['free_bits']<=a['bits'],k)
        check(0<=a['rich_hits']<=a['hits']<=a['groups']<=a['coeff']<=w*a['groups'],k)
        check(a['causal']<=a['grid']+.001 and 0<=a['grid']<=a['lower']+.001 and a['lower']<=a['upper']+.05,k)
        check(a['grid']-a['causal']<=128*math.log2(37)+.01,k)
    old=read(G/'paired.json')
    check([v['source']for v in old]==[r['input']for r in data[:10]],'V2 align')
    base=sum(r['V2']['bytes']for r in old)
    check(base==13187038 and total(data[:10],'v33')==B and (B-base*97//100)*8==1012440,'threshold')
    main=panel(data[:10],lookup)
    extra=panel(data[10:],lookup,main['width'])
    status='ADVANCE'if main['pass_rate']and extra['pass_rate']else 'STOP_FAMILY' if main['optimistic']<T else 'NOT_ESTABLISHED'
    return dict(decision=status,v2=base,v33=B,three_pct_bytes=base*97//100,target_bytes=B-T//8,
            threshold=T,threshold_pct=100*T/(8*B),primary=main,transfer=extra)

def match(x,y):
    if isinstance(x,dict):return x.keys()==y.keys() and all(match(x[k],y[k])for k in x)
    if isinstance(x,list):return len(x)==len(y)and all(match(i,j)for i,j in zip(x,y))
    return abs(x-y)<.01 if isinstance(x,float)else x==y

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scores',type=Path,default=H/'scores.csv')
    p.add_argument('--observed',type=Path,default=H/'observed.json')
    p.add_argument('--traces',type=Path)
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    out=evaluate(a.observed,a.scores,a.traces)
    if a.write:
        with (H/'summary.json').open('x')as f:f.write(json.dumps(out,indent=2)+'\n')
    else:check(match(out,read(H/'summary.json')),'published totals')
    print(out['decision'])
    for key in ('primary','transfer'):
        m=out[key]
        print(key,{k:round(v,3)if type(v)==float else v for k,v in m.items()if k not in ('widths','files')})
