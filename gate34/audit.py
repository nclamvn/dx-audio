"""Reproduce the decision from observations or validate archives on disk."""
from pathlib import Path
import argparse,csv,hashlib,io,json,math,re,statistics
from inputs import need,panel,HERE,digest

ORDER=('V2','V34','V33','noPair','noSplit','neither')
PREFIX=dict(V2=b'DXV2',V34=b'DX34\x01\x0b',V33=b'DX33\x01,',
            noPair=b'DX34\x01\x02',noSplit=b'DX34\x01\x09',neither=b'DX34\x01\x00')
STAGES=('forecast','paired','V33','noPair','noSplit','neither')

def read(path):
    return json.loads(path.read_bytes())

def evidence(root=HERE):
    return {s:read(root/(s+'.json'))for s in STAGES}

def validate_dev():
    dev=read(HERE/'development.json')
    p={r['id']:r for r in read(HERE.parent/'gate33/panel.json')}
    a={r['id']:r for r in read(HERE.parent/'gate33/paired.json')}
    ref={r['id']:r['V32']['bytes'] for r in read(HERE.parent/'gate33/reference.json')}
    need(len(dev)==6 and len(set(t['id']for t in dev))==6,'dev count')
    for u in dev:
        k=u['id']
        need(p[k]['sha256']==u['source'],'dev hash')
        for n in ('V2','V33'):need(a[k][n]['bytes']==u[n],'old results')
        for v in u.get('checks',{}).values():
            need(v['restored']==u['source'] and v['cmp']==0,'dev decode')
        if 'checks'in u:
            need(u['checks']['0']['bytes']==ref[k],'dev reference')
            if 'screen'in u:need(u['checks']['11']['bytes']==u['screen']['11']['bytes'],'dev replicate')
    need(len({t['bytes']for t in dev[-1]['checks'].values()})==1,'mono control')
    return {m:sum(u['screen'][m]['bytes']for u in dev[:5])for m in ['3','7','11','15']}

def timer(x):
    for name in ('cpu','wall'):
        t=x[name]
        need(isinstance(t,(float,int)) and math.isfinite(t) and t>0,'timer')

def archive_entry(v,r):
    need(v['restored']==r['sha256'] and v['length']==r['bytes'],'restoration')
    need(v['different_bytes']==0 and v['cmp']==0,'byte check')
    need(re.fullmatch('[0-9a-f]{64}',v['archive']) and type(v['bytes'])is int and v['bytes']>78,'archive')
    timer(v['encode'])
    timer(v['decode'])

def archive_file(path,n,v,r):
    z=path.read_bytes()
    need(len(z)==v['bytes'] and z.startswith(PREFIX[n]) and digest(z)==v['archive'],path)
    i=4 if n=='V2' else 6
    need(int.from_bytes(z[i:i+8],'big')==r['bytes'] and z[i+8:i+40].hex()==r['sha256'],'header')
    need(hashlib.sha256(z[4:i]+z[i+72:]).digest()==z[i+40:i+72],'payload')
    return z

def verify_forecast(m,r):
    need(m['sha256']==r['sha256'] and m['mask']==11 and m['input_bytes']==r['bytes'],'model selection')
    bits=m['model_bits']
    b=m['allowance_bits']
    h=m['overhead_bytes']
    need(b>0 and h>=78 and bits>0,'cost')
    need(round(h+(bits+.2*b)/8)==m['predicted_bytes'] and math.ceil(h+(bits+b+10)/8)==m['ceiling_bytes'],'budget')
    need({t.split('_')[0] for t in m['ledger']}==set(r['modes']),'mode coverage')
    for tag,x in m['ledger'].items():
        need(re.fullmatch(r'(ms|lr)_[01]_(nz|mag|sign|escape)',tag),'event')
        need(x['events']>0 and 0<=x['bits']<=16*x['events']+.01,'binary cost')
    need(sum(x['bits']for x in m['ledger'].values())<=bits+.01,'total cost')

def diff(x,y):
    return 100*(x-y)/x

def rows(d,folder=None):
    P=panel()
    for s in STAGES:need(len(d[s])==len(P),s)
    out=[]
    for i,r in enumerate(P):
        k=r['id']
        for s in STAGES:
            e=d[s][i]
            need((e['source'],e['bytes'],e['stage'],e['index'],e['id'])==
                 (r['sha256'],r['bytes'],s,i,k),'alignment')
            if s not in ('forecast','paired'):need(e['order']==[s],'control')
        pair=d['paired'][i]
        need(pair['order']==(['V34','V2'] if i%2 else ['V2','V34']),'pair order')
        need(len(pair['affinity'])==1,'pair must use one CPU')
        m=d['forecast'][i]['budget']
        verify_forecast(m,r)
        timer(d['forecast'][i]['cost'])
        frames=sum(r['modes'].values())
        row=dict(id=k,title=r['title'],MP3=r['bytes'],ms_frames=r['modes'].get('ms',0),
                 lr_frames=r['modes']['lr'],ms_pct=100*r['modes'].get('ms',0)/frames,
                 rate_kbps=int(r['bit_rate'])/1000,seconds=float(r['duration']),
                 predicted=m['predicted_bytes'],ceiling=m['ceiling_bytes'],
                 forecast_cpu=d['forecast'][i]['cost']['cpu'],cpu_index=pair['affinity'][0])
        for n in ORDER:
            v=(pair if n in ('V2','V34')else d[n][i])[n]
            archive_entry(v,r)
            if folder:archive_file(folder/(k+'.'+n+'.bin'),n,v,r)
            row[n]=v['bytes']
        row.update(saved=row['V2']-row['V34'],gain=diff(row['V2'],row['V34']),
                   saved33=row['V33']-row['V34'],mp3_gain=diff(row['MP3'],row['V34']),
                   pair_gain=row['noPair']-row['V34'],split_gain=row['noSplit']-row['V34'],
                   joint_gain=row['neither']-row['V34'],
                   interaction=row['noPair']+row['noSplit']-row['neither']-row['V34'],
                   error=row['V34']-row['predicted'],error_pp=100*abs(row['V34']-row['predicted'])/row['MP3'])
        for direc in ['encode','decode']:
            for meter in ['cpu','wall']:
                a=direc+'_'+meter
                for n in ('V2','V34'):row[n+'_'+a]=pair[n][direc][meter]
                row[a]=row['V34_'+a]/row['V2_'+a]
        out.append(row)
    return out

def totals(rs):
    s={k:sum(r[k]for r in rs)for k in ['MP3',*ORDER,'predicted','ceiling','forecast_cpu','ms_frames','lr_frames',
            'saved','saved33','pair_gain','split_gain','joint_gain','interaction']}
    s['files']=len(rs)
    for n in ('V2','V33','MP3','noPair','noSplit','neither'):
        s[n+'_pct']=diff(s[n],s['V34'])
        s[n+'_wins']=sum(r[n]>r['V34']for r in rs)
        s[n+'_ties']=sum(r[n]==r['V34']for r in rs)
    s.update(target=97*s['V2']//100,margin=97*s['V2']//100-s['V34'],
            median=statistics.median(t['gain']for t in rs),
            individual3=sum(100*r['V34']<=97*r['V2']for r in rs),
            covered=sum(t['ceiling']>=t['V34']for t in rs),max_error=max(abs(t['error'])for t in rs),
            max_pp=max(t['error_pp']for t in rs))
    s['time']={}
    for col in ('encode_cpu','decode_cpu','encode_wall','decode_wall'):
        a=sum(r['V2_'+col]for r in rs)
        b=sum(r['V34_'+col]for r in rs)
        vals=sorted(r[col] for r in rs)
        s['time'][col]=dict(V2=a,V34=b,pooled=b/a,median=statistics.median(vals),
                            p90=vals[math.ceil(.9*len(vals))-1],maximum=vals[-1],
                            over=[r['id']for r in rs if r[col]>3])
    return s

def verdict(s):
    return dict(size=100*s['V34']<=97*s['V2'],encode=s['time']['encode_cpu']['median']<=3,
                decode=s['time']['decode_cpu']['median']<=3,
                forecast=s['max_pp']<=.02 and s['covered']==s['files'])

def assess(d,folder=None):
    rs=rows(d,folder)
    s=totals(rs)
    checks=verdict(s)
    result=dict(status='PASS' if all(checks.values())else 'OPEN',checks=checks,
        every_cpu_within_3=all(s['time'][t+'_cpu']['maximum']<=3 for t in ['encode','decode']),
        verified=len(rs)*len(ORDER),primary=s,development=validate_dev(),
        lr_only=totals([t for t in rs if not t['ms_frames']]),
        mixed=totals([t for t in rs if t['ms_frames']]),
        omit_one={r['id']:diff(s['V2']-r['V2'],s['V34']-r['V34']) for r in rs})
    return result,rs

def csv_table(rs):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rs[0]),lineterminator='\n')
    w.writeheader()
    for r in rs:w.writerow({k:round(v,9)if type(v)==float else v for k,v in r.items()})
    return buf.getvalue()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--runs',type=Path)
    cli.add_argument('--write',action='store_true')
    a=cli.parse_args()
    d=evidence(a.runs or HERE)
    q,r=assess(d,a.runs)
    if a.runs:
        for s in STAGES[1:]:
            for new,old in zip(d[s],read(HERE/(s+'.json')),strict=True):
                for n in new['order']:need(new[n]['archive']==old[n]['archive'],('stream',n,new['id']))
        for x,y in zip(d['forecast'],read(HERE/'forecast.json'),strict=True):
            for f in ['predicted_bytes','ceiling_bytes']:need(x['budget'][f]==y['budget'][f],f)
    else:
        for n,v in [('summary.json',json.dumps(q,indent=2)+'\n'),('tracks.csv',csv_table(r))]:
            if a.write:(HERE/n).write_text(v)
            else:need((HERE/n).read_text()==v,n)
    print(q['status'],q['checks'],q['primary']['V2_pct'],q['primary']['margin'],q['verified'])

if __name__=='__main__':main()
