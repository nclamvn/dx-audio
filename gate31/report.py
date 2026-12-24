"""Audit V3.1 records and reproduce the decision. Times are descriptive, not gates."""
from pathlib import Path
import argparse,csv,json,hashlib,math,sys
from statistics import mean,median
HERE=Path(__file__).resolve().parent
MODES=('packMP3','V2','C','T','D','CTD')

def read(path):
    return json.loads(path.read_bytes())

def index(rows):
    d={r['id']:r for r in rows}
    if len(d)!=14 or len(rows)!=14:raise ValueError('Missing or duplicated records')
    return d

def inputs(src):
    data={m:index(read(src/(m+'.json'))) for m in (*MODES,'preflight')}
    return index(read(HERE/'holdout.json')),data

def reduction(new,base):
    return (base-new)*100/base

def evaluate(docs,data):
    if any(set(a)!=set(docs) for a in data.values()):raise ValueError('Wrong records')
    if len({d['sha256'] for d in docs.values()})!=14:raise ValueError('Duplicate inputs')
    rows=[]
    for k,d in docs.items():
        b=d['bytes'];f=data['preflight'][k]
        if f['sha256']!=d['sha256'] or f['mask']!=7 or f['input_bytes']!=b:raise ValueError(k)
        if (f['predicted_bytes']!=round(f['overhead_bytes']+(f['model_bits']+.2*f['allowance_bits'])/8)
            or f['ceiling_bytes']!=math.ceil(f['overhead_bytes']+(f['model_bits']+f['allowance_bits']+10)/8)):
            raise ValueError('Forecast formula '+k)
        r=dict(id=k,title=d['title'],author=d['author'],input_bytes=b)
        ok=0
        for m in MODES:
            a=data[m][k]
            r[m]=a['stored_bytes']
            ok+=int(a['different_bytes']==0 and a['restored_bytes']==a['input_bytes']==b
                     and a['restored_sha256']==a['sha256']==d['sha256']
                     and a['stored_bytes']>0 and len(bytes.fromhex(a['archive_sha256']))==32)
        c=r['CTD'];v=r['V2']
        r.update(predicted=f['predicted_bytes'],ceiling=f['ceiling_bytes'],
                 error_bytes=f['predicted_bytes']-c,error_pp=abs(f['predicted_bytes']-c)*100/b,
                 delta_bytes=v-c,gain_vs_v2_pct=reduction(c,v),saved_vs_mp3_pct=reduction(c,b),
                 predicted_meets_3=100*f['predicted_bytes']<=97*v,meets_3=100*c<=97*v,
                 verified=ok,enc_s=data['CTD'][k]['encode_s'],dec_s=data['CTD'][k]['decode_s'],
                 estimate_s=f['elapsed_s'])
        rows.append(r)
    total=sum(r['input_bytes'] for r in rows)
    v=sum(r['V2'] for r in rows);c=sum(r['CTD'] for r in rows)
    s=dict(files=len(rows),authors=len({r['author'] for r in rows}),input_bytes=total,verified=sum(r['verified'] for r in rows),
           target_max_bytes=v*97//100,margin_bytes=v*97//100-c,methods={})
    for m in MODES:
        n=sum(r[m] for r in rows)
        s['methods'][m]=dict(bytes=n,delta_bytes=v-n,gain_vs_v2_pct=reduction(n,v),
          reduction_pct=reduction(n,total),wins=sum(r[m]<r['V2'] for r in rows),
          regressions=sum(r[m]>r['V2'] for r in rows),
          median_encode_s=median(a['encode_s'] for a in data[m].values()),
          median_decode_s=median(a['decode_s'] for a in data[m].values()))
    s['gain_vs_pack_pct']=reduction(c,s['methods']['packMP3']['bytes'])
    s['extra_vs_T_bytes']=s['methods']['T']['bytes']-c
    s['gain_median_pct']=median(r['gain_vs_v2_pct'] for r in rows)
    s['mean_abs_error_bytes']=mean(abs(r['error_bytes']) for r in rows)
    s['max_abs_error_bytes']=max(abs(r['error_bytes']) for r in rows)
    s['max_abs_error_pp']=max(r['error_pp'] for r in rows)
    s['ceiling_failures']=sum(r['CTD']>r['ceiling'] for r in rows)
    s['predicted_sum']=sum(r['predicted'] for r in rows)
    s['prediction_correct_3']=sum(r['predicted_meets_3']==r['meets_3'] for r in rows)
    s['median_encode_ratio']=median(r['enc_s']/data['V2'][r['id']]['encode_s'] for r in rows)
    s['median_decode_ratio']=median(r['dec_s']/data['V2'][r['id']]['decode_s'] for r in rows)
    s['median_estimate_ratio']=median(r['estimate_s']/r['enc_s'] for r in rows)
    s['count_3']=sum(r['meets_3'] for r in rows)
    for g in (35,40):s['count_'+str(g)]=sum(100*r['CTD']<=(100-g)*r['input_bytes'] for r in rows)
    leave=[]
    for author in sorted(set(r['author'] for r in rows)):
        keep=[r for r in rows if r['author']!=author]
        leave.append(reduction(sum(r['CTD'] for r in keep),sum(r['V2'] for r in keep)))
    s['leave_author_out_range_pct']=[min(leave),max(leave)]
    s['forecast_pass']=s['max_abs_error_pp']<=.02 and not s['ceiling_failures']
    s['byte_pass']=s['verified']==len(rows)*len(MODES)
    s['size_pass']=100*c<=97*v
    s['gate_pass']=s['forecast_pass'] and s['byte_pass'] and s['size_pass']
    return rows,s

def audit_files():
    for line in (HERE/'evidence.sha256').read_text().splitlines():
        h,f=line.split('  ',1)
        if hashlib.sha256((HERE/f).read_bytes()).hexdigest()!=h:raise ValueError('Changed '+f)
def audit(src=HERE):
    audit_files()
    docs,data=inputs(src)
    rows,s=evaluate(docs,data)
    if src.resolve()!=HERE:
        _,reference=inputs(HERE)
        for m in MODES:
            for k in docs:
                for field in ('stored_bytes','archive_sha256'):
                    if data[m][k][field]!=reference[m][k][field]:raise ValueError((m,k,field))
        for k in docs:
            for field in ('predicted_bytes','ceiling_bytes'):
                if data['preflight'][k][field]!=reference['preflight'][k][field]:raise ValueError((k,field))
    return rows,s

def export(rows,s,folder):
    with (folder/'results.csv').open('x',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({k:round(v,8) if type(v)==float else v for k,v in r.items()})
    with (folder/'summary.json').open('x') as f:json.dump(s,f,indent=2);f.write('\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trial',type=Path,default=HERE)
    args=p.parse_args()
    rows,s=audit(args.trial)
    print(json.dumps(s,indent=2))
    sys.exit(0 if s['gate_pass'] else 1)
