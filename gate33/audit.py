"""Recompute the locked V3.3 verdict from the observations, without audio."""
from pathlib import Path
import argparse,csv,hashlib,io,json,math,re,statistics
here=Path(__file__).resolve().parent
root=here.parent
sha_panel='d6e7668c4eeb8221b8978aa516e4bce5974be16bc8ce5850fdfb0cd652d24511'
TAGS=('nonzero','threshold','sign','extension')
CELLS=('L1','L2','S1','S2')
METRICS=('base','fixed','mixed')
def check(x,msg):
    if not x:raise ValueError(msg)
def read(f):return json.loads(f.read_bytes())
def evidence(path=here,devpath=None):
    d={n:read(path/(n+'.json'))for n in ['forecast','paired','reference','forced','baseline']}
    d['dev']=read((devpath or path)/'dev.json')
    return d
def verify_panel(panel):
    old=sum((read(root/name)for name in ['benchmark/tracks.json','gate3/holdout.json','gate31/holdout.json','gate31b/panelA.json','gate31b/panelB.json','gate32/holdout.json']),[])
    hashes={d['sha256']for d in panel}
    check(len(panel)==len(hashes)==28 and not hashes.intersection(d['sha256'] for d in old),'duplicate input')
    check(len({r['source']for r in panel[:10]})==10 and all(t['primary']==(i<10) for i,t in enumerate(panel)),'primary unit')
    check(all(t['license']=='CC0' and t['codec_name']=='mp3' and t['bytes']>0 for t in panel),'source eligibility')
    check(all(t['group']=='as_received' and t['author'].casefold() not in {s['author'].casefold()for s in old}for t in panel[:4]),'natural files')
    check([v['cell']for v in panel[4:10]]==['L1','S2','S1','L2','L1','S2'],'fixed allocation')
    check(len({r['source_sha256']for r in panel[4:]})==6,'distinct excerpts')
    for r in panel[4:10]:
        copies=[t for t in panel if t['source']==r['source']]
        check(len(copies)==4 and set(t['cell'] for t in copies)==set(CELLS),'missing cell')
        for t in copies:
            check(t['source_sha256']==r['source_sha256'] and t['start']==r['start'] and
                  t['channels']==int(t['cell'][1]) and t['encoder']==('libmp3lame'if t['cell'][0]=='L'else 'libshine'),'matched cells')
def verified(x,t):
    check(x['length']==t['bytes'] and x['restored']==t['sha256'] and x['cmp']==0 and x['different_bytes']==0,'recovery failed')
    check(x['bytes']>78 and re.fullmatch(r'[0-9a-f]{64}',x['archive']),'archive record')
    for d in ['encode','decode']:
        check(all(x[d][m]>0 and math.isfinite(x[d][m])for m in ('cpu','wall')),'timer')
def gain(v,z):return 100*(v-z)/v
def summarize(rows):
    total=lambda col:sum(t[col]for t in rows)
    s={k:total(k)for k in ['MP3','V2','V32','fixed','V33','predicted','forecast_cpu','forecast_wall','duration']}
    s['files']=len(rows)
    for k in ('MP3','V2','V32','fixed'):
        s[k+'_saved']=s[k]-s['V33']
        s[k+'_pct']=gain(s[k],s['V33'])
        s[k+'_wins']=sum(r[k]>r['V33']for r in rows)
        s[k+'_losses']=sum(r[k]<r['V33']for r in rows)
    s.update(target=97*s['V2']//100,margin=97*s['V2']//100-s['V33'],median_gain=statistics.median(t['gain_pct']for t in rows),
             at_least_3=sum(100*r['V33']<=97*r['V2'] for r in rows),
             max_pp=max(t['error_pp']for t in rows),max_B=max(abs(t['error_B'])for t in rows),
             ceilings=sum(t['ceiling']>=t['V33']for t in rows))
    times={}
    for direction in ('encode','decode'):
        for meter in ('cpu','wall'):
            col=direction+'_'+meter
            x=sorted(t[col+'_ratio']for t in rows)
            times[col]=dict(median=statistics.median(x),p90=x[math.ceil(len(x)*.9)-1],max=x[-1],over3=sum(v>3 for v in x))
            for name in ('V2','V33'):
                sec=total(name+'_'+col)
                times[col][name]=dict(seconds=sec,MB_per_s=s['MP3']/(1e6*sec),audio_rate=s['duration']/sec)
    s['timing']=times
    s['bits']={k:{m:total(k+'_'+m) for m in ('events','v2','base','fixed','mixed','fallback','partial','full')}for k in TAGS}
    for k in ['v2','base','fixed']:
        projected=sum(r[k]-r['mixed'] for r in s['bits'].values())
        s[k+'_ideal_gain_bits']=projected
        s[k+'_other_bits']=8*s[dict(v2='V2',base='V32',fixed='fixed')[k]+'_saved']-projected
    return s
def rows_for(panel,d):
    verify_panel(panel)
    for key in ['paired','reference','forced','forecast','baseline']:check(len(d[key])==28,'missing '+key)
    rows=[]
    for i,t in enumerate(panel):
        p,c,f,q,b=[d[x][i]for x in ['paired','reference','forced','forecast','baseline']]
        k=t['id']
        for z in (p,c,f,q):
            check((z['id'],z['source'],z['size'],z['index'])==(k,t['sha256'],t['bytes'],i),'input '+k)
        check(b['id']==k and b['archive']==p['V2']['archive'],'instrumented V2')
        check(p['order']==(['V2','V33']if not i%2 else ['V33','V2']) and c['order']==['V32']and f['order']==['fixed'],'order')
        streams=dict(V2=p['V2'],V33=p['V33'],fixed=f['fixed'],V32=c['V32'])
        for st in streams.values():verified(st,t)
        v,a,y,z=[streams[n]['bytes']for n in ('V2','V32','fixed','V33')]
        m=q['forecast']
        check(m['sha256']==t['sha256'] and m['input_bytes']==t['bytes'] and m['mask']==44,'profile')
        bits=m['model_bits']; pad=m['allowance_bits']; head=m['overhead_bytes']
        check(m['predicted_bytes']==round(head+(bits+.2*pad)/8) and
              m['ceiling_bytes']==math.ceil(head+(bits+pad+10)/8),'forecast arithmetic')
        r=dict(id=k,source=t['source'],group=t['group'],cell=t.get('cell','original'),primary=t['primary'],
               kbps=int(t['bit_rate'])/1000,duration=float(t['duration']),MP3=t['bytes'],V2=v,V32=a,fixed=y,V33=z,
               gain_pct=gain(v,z),gain_MP3_pct=gain(t['bytes'],z),saved_V2=v-z,saved_V32=a-z,saved_fixed=y-z,
               predicted=m['predicted_bytes'],ceiling=m['ceiling_bytes'],error_B=z-m['predicted_bytes'],
               error_pp=100*abs(z-m['predicted_bytes'])/t['bytes'],forecast_cpu=q['cost']['cpu'],forecast_wall=q['cost']['wall'])
        for direct in ['encode','decode']:
            for meter in ('cpu','wall'):
                col=direct+'_'+meter
                for n in ('V2','V33'):r[n+'_'+col]=p[n][direct][meter]
                r[col+'_ratio']=p['V33'][direct][meter]/p['V2'][direct][meter]
        for name in TAGS:
            rec=m['ledger'][name];obs=b['ledger'][name]
            check(obs['events']==rec['events']==sum(rec[h] for h in ['fallback','partial','full']),'event ledger')
            check(all(0<=rec[h]<=rec['events'] for h in ['fallback','partial','full']),'mode totals')
            if name=='extension':check(rec['base']==rec['mixed']==rec['fixed'],'extension changed')
            for key in METRICS:check(0<=rec[key]<=16*rec['events']+1e-6,'cost')
            r[name+'_v2']=obs['bits']
            for key,n in rec.items():r[name+'_'+key]=n
        # Non-mixer symbols and headers match across 32 / forced / 33.
        # Rounding, arithmetic precision, termination and padding need not match.
        check(sum(r[h+'_mixed']for h in TAGS)<=bits+.01,'excess cost')
        for col,physical in [('base',a),('fixed',y)]:
            diff=sum(r[h+'_'+col]-r[h+'_mixed']for h in TAGS)
            check(abs(8*(physical-z)-diff)<=pad+16,'counterfactual reconciliation')
            r['gap_'+col+'_bits']=8*(physical-z)-diff
        rows.append(r)
    return rows
def verdict(primary,allrows):
    return dict(size=100*primary['V33']<=97*primary['V2'],beats_32=primary['V33']<primary['V32'],
        encode=primary['timing']['encode_cpu']['median']<=3,decode=primary['timing']['decode_cpu']['median']<=3,
        estimate=allrows['max_pp']<=.02 and allrows['ceilings']==28)
def assess(d):
    check(hashlib.sha256((here/'panel.json').read_bytes()).hexdigest()==sha_panel,'panel changed')
    rs=rows_for(read(here/'panel.json'),d)
    a=rs[:10]
    p=summarize(a);allrows=summarize(rs)
    checks=verdict(p,allrows)
    dev=sorted(read(root/'gate31/holdout.json'),key=lambda x:x['bytes'])[:5]
    check(len(d['dev'])==5,'development count')
    for t,r in zip(dev,d['dev']):
        check(t['id']==r['id']and t['sha256']==r['source'],'development id')
        for name in ['V33','fixed']:verified(r[name],t)
    gallery={k:summarize([r for r in rs if r['cell']==k]) for k in CELLS}
    units=[r['source']for r in rs[4:10]]
    paired={}
    for x,y in [('S1','L1'),('S2','L2'),('L2','L1'),('S2','S1')]:
        values={u:{r['cell']:r['gain_pct']for r in rs if r['source']==u}for u in units}
        delta={u:z[x]-z[y]for u,z in values.items()}
        paired[x+'_minus_'+y]=dict(pp=delta,mean=statistics.mean(delta.values()),median=statistics.median(delta.values()),positive=sum(v>0 for v in delta.values()))
    return dict(primary=p,as_received=summarize(a[:4]),controlled_primary=summarize(a[4:]),
                crossed=gallery,paired_differences=paired,all_files_descriptive=allrows,
                omit_one={r['id']:gain(p['V2']-r['V2'],p['V33']-r['V33'])for r in a},
                checks=checks,status='PASS'if all(checks.values())else 'OPEN',
                dev={n:sum(t[n]['bytes'] for t in d['dev'])for n in ['V33','fixed']},
                verified_archives=len(rs)*4,dev_archives=len(dev)*2,v2_replays=len(rs)),rs
def table(rs):
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=list(rs[0]),lineterminator='\n')
    writer.writeheader()
    for r in rs:writer.writerow({k:round(v,9) if isinstance(v,float)else v for k,v in r.items()})
    return buf.getvalue()
def audit_replay(path,devpath):
    d=evidence(path,devpath);old=evidence()
    stats,_=assess(d)
    for stage in ('paired','reference','forced','dev'):
        for a,b in zip(d[stage],old[stage],strict=True):
            for name in b['order']:
                check(a[name]['archive']==b[name]['archive'],('stream',name,b['id']))
    for a,b in zip(d['forecast'],old['forecast'],strict=True):
        for k in ['predicted_bytes','ceiling_bytes','ledger']:check(a['forecast'][k]==b['forecast'][k],k)
    check(d['baseline']==old['baseline'],'V2 ledger')
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    p.add_argument('--replay',nargs=2,type=Path)
    args=p.parse_args()
    if args.replay:
        stats=audit_replay(*args.replay)
    else:
        stats,rs=assess(evidence())
        for fname,value in [('summary.json',json.dumps(stats,indent=2)+'\n'),('tracks.csv',table(rs))]:
            path=here/fname
            if args.write:path.write_text(value)
            else:check(path.read_text()==value,fname)
    print(stats['status'],stats['checks'],stats['primary']['V2_pct'],stats['primary']['margin'])
