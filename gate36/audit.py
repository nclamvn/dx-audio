"""Rebuild all totals and the V3.6 preflight decision from signed-off records."""
from observe import *
B,T=12917981,1032944
GROUPS=dict(tags=[1,2],headers=[3,4,5,6,7,8,16,17,18,19,29],
            regions=[9,10,11,12,13,14,15,22,23],scales=[20,21],
            extensions=[24,25,32],auxiliary=[26,27,28,30,31])
def total(rows,k):return sum(r[k]for r in rows)
def fee(o):return 128+math.ceil(10+o['scale_sum']/((2**29-o['peak'])*math.log(2)))
def budget(v):return T*v/B
def close(a,b):return abs(a-b)<.01
def csvread(p):
    with p.open()as f:return list(csv.DictReader(f))
def normalize(raw,o,z):
    k=o['id']
    result=[]
    check(len(raw)==32,k)
    for j,r in enumerate(raw,1):
        name=names[j]
        check(k==r['id'] and name==r['name'] and j==int(r['field']),'order')
        a={t:float(x) for t,x in r.items()if t not in ('id','name','field')}
        check(all(math.isfinite(x)for x in a.values()),k)
        h=z['fields'][name]
        check(close(h['bits'],a['bits'])and a['symbols']==h['symbols'],(k,name))
        check(a['contexts'].is_integer() and 0<=a['contexts']<=min(a['symbols'],80),k)
        check((a['contexts']==0)==(a['symbols']==0),k)
        check(0<=a['grid']<=a['lower']+.001 and a['lower']<=a['upper']+.02,k)
        check(a['causal']<=a['grid']+.001 and a['grid']-a['causal']<=math.log2(31)*a['contexts']+.001,k)
        check(a['lower']<=a['bits']+.001,k)
        for t in ('raw_mix','raw_back','rank_mix','rank_back'):
            check(-math.log2(7)*a['contexts']-.01<=a[t]<=a['grid']+.01,(k,t))
        a.update(symbols=int(a['symbols']),contexts=int(a['contexts']),steps=h['steps'])
        result.append(a)
    check(close(total(result,'bits'),o['all_bits']-o['bits']),k)
    return result

def aggregate(a):
    return {k:total(a,k)for k in a[0]}

def panel(ref,rows):
    files=[]
    for o,a in zip(ref,rows,strict=True):
        v=o['v33'];g=total(a,'causal');t=budget(v);n=g-fee(o)
        tag=sum(a[i-1]['causal']for i in GROUPS['tags'])
        files.append(dict(id=o['id'],mp3=o['mp3'],v33=v,bits=total(a,'bits'),gross=g,
                tags=tag,fee=fee(o),net=n,net_pct=n*100/(8*v),hurdle=t,
                excess=n-t,no_tags=n-tag,upper=total(a,'upper')+1))
    v=total(files,'v33');t=budget(v)
    net=total(files,'net')
    fields={names[i]:aggregate([a[i-1]for a in rows])for i in range(1,33)}
    groups={name:aggregate([fields[names[i]]for i in ids])for name,ids in GROUPS.items()}
    stats=aggregate(list(fields.values()))
    check(close(total(list(groups.values()),'causal'),stats['causal']),'groups')
    check(close(total(list(groups.values()),'bits'),stats['bits']),'coverage')
    hold=total(files,'no_tags')
    loo=[]
    for f in files:
        remain=v-f['v33']
        loo.append(dict(removed=f['id'],net=net-f['net'],goal=budget(remain),
                       pct=(net-f['net'])*100/(8*remain),passes=net-f['net']>=budget(remain)))
    return dict(n=len(files),v33=v,source=total(files,'mp3'),core=total(ref,'bits'),all_cost=total(ref,'all_bits'),
        overhead=v*8-total(ref,'all_bits'),hurdle=t,rate_needed_pct=100*t/stats['bits'],
        totals=stats,upper_free=stats['upper']+len(files),fees=total(files,'fee'),net=net,net_pct=100*net/(8*v),
        excess=net-t,attainment_pct=100*net/t,pass_net=net>=t,net_hold_tags=hold,
        excess_hold_tags=hold-t,upper_hold_tags=stats['upper']-groups['tags']['upper']+len(files),
        above=sum(r['excess']>=0 for r in files),benefit=sum(r['net']>0 for r in files),
        leave_one_out=loo,groups=groups,files=files,fields=fields)

def decision(a,b):
    if a['pass_net'] and b['pass_net']:return 'ADVANCE_TO_CODEC_TRIAL'
    return 'STOP_FAMILY' if a['upper_free']<T else 'NOT_ESTABLISHED'

def evaluate(root=H,traces=None):
    check(sorted(i for v in GROUPS.values()for i in v)==list(range(1,33)),'partition')
    ref=sources()
    check(total(ref[:10],'v33')==B and total(ref[10:],'v33')==7836303,'baseline')
    a=read(root/'observed.json')
    raw=csvread(root/'scores.csv')
    replay=csvread(root/'replay.csv')
    rec=(root/'reproduction.txt').read_text().splitlines()
    check(len(raw)==len(ref)*32,'scores')
    normalized=[]
    for i,(o,z,m,line)in enumerate(zip(ref,a,replay,rec,strict=True)):
        k=o['id']
        validate(o,z)
        check(line==k+' DX33 profile 44 identical','reproduction')
        if traces:
            p=traces/(k+'.trace')
            check(digest(p)==z['trace']and p.stat().st_size==32*sum(z['fields'][name]['symbols']for name in names[1:]),k)
        rows=normalize(raw[i*32:(i+1)*32],o,z)
        check(m['id']==k and 0<=float(m['max_abs_error'])<.001 and 0<=float(m['sum_abs_error'])<.032,k)
        check(abs(total(rows,'causal')-float(m['sequential_bits']))<=float(m['sum_abs_error'])+1e-6,k)
        normalized.append(rows)
    p=panel(ref[:10],normalized[:10])
    q=panel(ref[10:],normalized[10:])
    check(abs(p['totals']['bits']-17353257.85245)<.01,'expected cost')
    v2=sum(o['V2']['bytes']for o in read(H.parent/'gate34/paired.json'))
    check(v2==13187038,'V2')
    return dict(decision=decision(p,q),v2=v2,primary_byte_target=B-T//8,relative_pct=T*100/(8*B),
         max_error=max(float(r['max_abs_error'])for r in replay),primary=p,secondary=q)

def compare(a,b):
    if isinstance(a,dict):return a.keys()==b.keys() and all(compare(a[k],b[k])for k in a)
    if isinstance(a,list):return len(a)==len(b)and all(compare(x,y)for x,y in zip(a,b))
    if isinstance(a,float):return close(a,b)
    return a==b
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--results',type=Path,default=H)
    cli.add_argument('--traces',type=Path)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    x=evaluate(args.results,args.traces)
    if args.write:write(H/'summary.json',x)
    else:check(compare(x,read(H/'summary.json')),'published totals')
    print(x['decision'])
    for label in ('primary','secondary'):
        m=x[label]
        print(label,{k:round(y,5)for k,y in m.items()if isinstance(y,(int,float))})
