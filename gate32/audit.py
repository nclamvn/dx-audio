"""Recompute acceptance and tables from raw local evidence. No audio needed."""
from pathlib import Path
from statistics import median
from math import ceil,isfinite
import csv,hashlib,random,json,re,argparse
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
TRACKS=10
DIGEST='2f8b083d839d3c25347ffe6251917e42c21e3d02ede7f9f1d5ec6addbe574a2d'
def must(ok,reason):
    if not ok:raise ValueError(reason)
def load(p):return json.loads(p.read_bytes())
def unique(panel):
    prior=sum((load(ROOT/n) for n in ['benchmark/tracks.json','gate3/holdout.json','gate31/holdout.json','gate31b/panelA.json','gate31b/panelB.json']),[])
    credit=lambda t:t['author'].strip().casefold()
    for fun in (credit,lambda t:t['sha256']):
        new=set(map(fun,panel))
        must(len(new)==TRACKS and not new.intersection(map(fun,prior)),'overlap or duplication')
def stages(base=HERE):
    return {s:load(base/(s+'.json')) for s in ['holdout','forecast','paired','reference','ablation','development','properties','trace']}
def quantile(x,p):return sorted(x)[ceil(p*len(x))-1]
def gain(a,b):return 100*(a-b)/a
def file_rows(ev):
    panel=ev['holdout']
    must(len(panel)==TRACKS,'incomplete panel')
    unique(panel)
    for group in ('forecast','paired','reference','ablation'):
        must(len(ev[group])==TRACKS,'missing measurement')
    rows=[]
    for i,t in enumerate(panel):
        k=t['id'];h=t['sha256'];n=t['bytes']
        must(t['license']=='CC0' and t['codec_name']=='mp3' and 200000<=n<=2800000 and
             float(t['duration'])>=15 and int(t['sample_rate'])>=32000,'eligibility')
        f,p,e,a=[ev[x][i] for x in ('forecast','paired','reference','ablation')]
        for r in [f,p,e,a]:
            must((r['id'],r['source'],r['index'],r['size'])==(k,h,i,n),'row mismatch')
        must(p['order']==(['V2','V32'] if i%2==0 else ['V32','V2']),'pair order')
        must(e['order']==['E'] and a['order']==['raw38'],'reference order')
        q=f['forecast']
        must((q['sha256'],q['mask'],q['input_bytes'])==(h,6,n),'wrong estimate')
        pp=q['overhead_bytes'];bits=q['model_bits'];s=q['allowance_bits']
        must(q['predicted_bytes']==round(pp+(bits+.2*s)/8) and q['ceiling_bytes']==ceil(pp+(bits+s+10)/8),'cost arithmetic')
        m={'V2':p['V2'],'E':e['E'],'raw38':a['raw38'],'V32':p['V32']}
        for r in m.values():
            must(r['bytes']>78 and re.fullmatch('[0-9a-f]{64}',r['archive']),'bad size or digest')
            must(r['length']==n and r['restored']==h and r['different_bytes']==0 and r['cmp']==0,'not bit-exact')
            for direction in ('encode','decode'):
                for meter in ('wall','cpu'):
                    v=r[direction][meter]
                    must(v>0 and isfinite(v),'timer')
        v,u,b,z=[m[key]['bytes'] for key in ['V2','E','raw38','V32']]
        row=dict(id=k,author=t['author'],kbps=int(t['bit_rate'])/1000,seconds=float(t['duration']),
                 MP3=n,V2=v,E=u,raw38=b,V32=z,vs_V2_bytes=v-z,vs_V2_pct=gain(v,z),
                 vs_MP3_pct=gain(n,z),vs_E_bytes=u-z,vs_raw38_bytes=b-z,
                 delta_to_target_bytes=97*v//100-z,estimate=q['predicted_bytes'],
                 ceiling=q['ceiling_bytes'],error_bytes=z-q['predicted_bytes'],
                 abs_error_pp=100*abs(z-q['predicted_bytes'])/n,
                 forecast_cpu=f['cost']['cpu'],forecast_wall=f['cost']['wall'],
                 different_bytes=0)
        for d in ['encode','decode']:
            for meter in ['cpu','wall']:
                for alg in ('V2','V32'):row[alg+'_'+d+'_'+meter]=m[alg][d][meter]
                row[d+'_'+meter+'_ratio']=m['V32'][d][meter]/m['V2'][d][meter]
        rows.append(row)
    return rows

def decision(rows):
    total=lambda k:sum(r[k] for r in rows)
    stats={k:total(k) for k in ['MP3','V2','E','raw38','V32','estimate','seconds','forecast_cpu','forecast_wall']}
    v,z=stats['V2'],stats['V32']
    target=v*97//100
    stats.update(target=target,margin=target-z,gain=gain(v,z),saved=gain(stats['MP3'],z),
                 V2_saved=gain(stats['MP3'],v),median_gain=median(r['vs_V2_pct'] for r in rows),
                 votes3=sum(r['delta_to_target_bytes']>=0 for r in rows),
                 MAE=sum(abs(r['error_bytes']) for r in rows)/len(rows),
                 worst_pp=max(r['abs_error_pp'] for r in rows),
                 worst_bytes=max(abs(r['error_bytes']) for r in rows),
                 ceiling_ok=sum(r['V32']<=r['ceiling'] for r in rows))
    for ref in ('V2','E','raw38'):
        stats[ref+'_wins']=sum(r[ref]>r['V32'] for r in rows)
        stats[ref+'_losses']=sum(r[ref]<r['V32'] for r in rows)
        stats[ref+'_benefit']=stats[ref]-z
        stats[ref+'_gain']=gain(stats[ref],z)
    timing={}
    for d in ('encode','decode'):
        for m in ('cpu','wall'):
            col=d+'_'+m
            vals=[r[col+'_ratio'] for r in rows]
            w=dict(median=median(vals),p90=quantile(vals,.90),peak=max(vals),
                   inside=sum(v<=3 for v in vals))
            for alg in ('V2','V32'):
                t=total(alg+'_'+col)
                w[alg+'_s']=t
                w[alg+'_MBps']=total('MP3')/1e6/t
                w[alg+'_realtime']=total('seconds')/t
            w['pooled']=w['V32_s']/w['V2_s']
            timing[col]=w
    stats['timing']=timing
    stats['leave_one_out']={r['id']:gain(v-r['V2'],z-r['V32']) for r in rows}
    rng=random.Random(20261225)
    def resample():
        sample=rng.choices(rows,k=len(rows))
        return gain(sum(r['V2'] for r in sample),sum(r['V32'] for r in sample))
    boot=sorted(resample() for _ in range(20000))
    stats['bootstrap95']=[quantile(boot,.025),quantile(boot,.975)]
    checks={'3pct':100*z<=97*v,'better_than_E':z<stats['E'],'exact':all(r['different_bytes']==0 for r in rows),
            'forecast':stats['worst_pp']<=.02 and stats['ceiling_ok']==len(rows),
            'encode':timing['encode_cpu']['median']<=3,'decode':timing['decode_cpu']['median']<=3}
    stats['checks']=checks
    stats['status']='PASS' if all(checks.values()) else 'OPEN'
    return stats

def diagnose(ev,rows):
    traces=ev['trace']
    must(len(traces)==len(rows),'trace count')
    for t,r,s in zip(ev['holdout'],rows,traces):
        must(t['id']==s['id'] and t['sha256']==s['restored'] and s['different_bytes']==0 and s['cmp']==0,'trace decode')
        must(s['coefficients']>=s['nonzero']>0 and s['mass_q4']>=16*s['nonzero'],'coefficients')
        for prefix in ('','corrected_'):
            must(0<=s[prefix+'hits2']<=2*s['nonzero'],'vote count')
            must(0<=s['nz_'+prefix+'q4' if prefix else 'nz_error_q4']<=s[prefix+'q4' if prefix else 'error_q4'],'error total')
        r.update(before_relative=s['nz_error_q4']/s['mass_q4'],after_relative=s['nz_corrected_q4']/s['mass_q4'],
                 before_hits=50*s['hits2']/s['nonzero'],after_hits=50*s['corrected_hits2']/s['nonzero'])
    total=lambda key:sum(r[key] for r in traces)
    return dict(coefficients=total('coefficients'),nonzero=total('nonzero'),
                relative_before=total('nz_error_q4')/total('mass_q4'),
                relative_after=total('nz_corrected_q4')/total('mass_q4'),
                mae_before=total('error_q4')/(16*total('coefficients')),
                mae_after=total('corrected_q4')/(16*total('coefficients')),
                signs_before=50*total('hits2')/total('nonzero'),signs_after=50*total('corrected_hits2')/total('nonzero'),
                better_rel=sum(r['after_relative']<r['before_relative'] for r in rows),
                better_hits=sum(r['after_hits']>r['before_hits'] for r in rows))

def inspect(ev):
    rows=file_rows(ev)
    props=ev['properties']
    must(props==dict(profile=6,rescaled_pairs=56454,reversed_updates=16384),'invariants')
    dev=sorted(load(ROOT/'gate31/holdout.json'),key=lambda t:t['bytes'])[:5]
    with (ROOT/'gate31b/tracks.csv').open() as f:e={r['id']:int(r['edge_archive']) for r in csv.DictReader(f)}
    d=ev['development']
    profiles=[0,1,2,3,6,22]
    must(len(d)==len(profiles)*len(dev),'development length')
    for t in dev:
        a=[r for r in d if r['id']==t['id']]
        must(sorted(r['profile'] for r in a)==profiles and all(r['diff']==0 and r['restored']==t['sha256'] for r in a),'development')
        must(next(r['bytes'] for r in a if not r['profile'])==e[t['id']],'reference size')
    devsizes={str(i):sum(r['bytes'] for r in d if r['profile']==i) for i in profiles}
    stats=decision(rows)
    stats.update(trace=diagnose(ev,rows),additional_decodes=len(rows),development=devsizes,verified_holdout_decodes=4*len(rows),verified_development_decodes=len(d))
    return stats,rows
def csv_text(rows):
    import io
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for r in rows:w.writerow({k:round(v,9) if isinstance(v,float) else v for k,v in r.items()})
    return out.getvalue()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    must(hashlib.sha256((HERE/'holdout.json').read_bytes()).hexdigest()==DIGEST,'unlocked manifest')
    stats,rows=inspect(stages())
    for name,content in [('tracks.csv',csv_text(rows)),('summary.json',json.dumps(stats,indent=2)+'\n')]:
        path=HERE/name
        if a.write:path.write_text(content)
        else:must(content==path.read_text(),'out of date '+name)
    print(stats['status'],stats['checks'],stats['gain'],stats['margin'])
