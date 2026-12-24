"""Recalculate all acceptance tests using sealed predictions and measured archives."""
from pathlib import Path
from statistics import mean,median
from hashlib import sha256
import json, argparse, math

HERE=Path(__file__).resolve().parent

def load(name):
    return json.loads((HERE/name).read_text(encoding='utf-8'))

def evaluate(predictions=HERE/'forecasts.json',actuals=HERE/'actuals.json',digest=None):
    if digest is None: digest=(HERE/'forecast.sha256').read_text().split()[0]
    if sha256(predictions.read_bytes()).hexdigest()!=digest:
        raise ValueError('Prediction digest mismatch')
    docs=load('holdout.json')
    rawpred=json.loads(predictions.read_bytes())
    rawact=json.loads(actuals.read_bytes())
    if not len(docs)==len(rawpred)==len(rawact)==11:raise ValueError('Wrong record count')
    preds={p['id']:p for p in rawpred}
    acts={a['id']:a for a in rawact}
    if set(preds)!=set(acts) or set(preds)!={d['id'] for d in docs} or len(acts)!=11:raise ValueError('Missing records')
    rows=[];bits={};cal={}
    for d in docs:
        k=d['id'];n=d['bytes'];a=acts[k];b=a['archive_bytes']
        f=preds[k]['fast'];s=preds[k]['score']
        ok=(a['match_v2'] and a['different_bytes']==0 and n==a['input_bytes']==f['input_bytes']==s['input_bytes']
            and a['recovered_sha256']==d['sha256']==f['sha256']==s['sha256'] and sum(a['bit_ledger'].values())==8*b)
        for name,amt in a['bit_ledger'].items():bits[name]=bits.get(name,0)+amt
        for name,amt in a['shadow_gain_bits'].items():cal[name]=cal.get(name,0)+amt
        r=dict(id=k,title=d['title'],input_bytes=n,fast_bytes=f['predicted_bytes'],score_bytes=s['predicted_bytes'],
             ceiling_bytes=s['v2_ceiling_bytes'],actual_bytes=b,actual_pct=100*(1-b/n),
             fast_err_pp=100*abs(f['predicted_bytes']-b)/n,score_err_pp=100*abs(s['predicted_bytes']-b)/n,
             fast_err_bytes=f['predicted_bytes']-b,score_err_bytes=s['predicted_bytes']-b,
             low_bytes=f['empirical_low_bytes'],high_bytes=f['empirical_high_bytes'],
             covered=f['empirical_low_bytes']<=b<=f['empirical_high_bytes'],
             fast_speedup=a['encoder_s']/f['elapsed_s'],score_speedup=a['encoder_s']/s['elapsed_s'],
             shadow_gain_bits=sum(a['shadow_gain_bits'].values()),integrity=ok)
        for g in (35,40):
            budget=n*(100-g)//100
            r['fast_'+str(g)]=f['target_'+str(g)]
            r['actual_'+str(g)]=b<=budget
            r['more_bytes_'+str(g)]=max(0,b-budget)
        rows.append(r)
    baseline=load('calibration.json')['constant_reduction_pct']
    n=sum(r['input_bytes'] for r in rows);b=sum(r['actual_bytes'] for r in rows)
    v=dict(files=len(rows),input_bytes=n,archive_bytes=b,saved_pct=100*(1-b/n),
           mean_pct=mean(r['actual_pct'] for r in rows),
           baseline_mae=mean(abs(r['actual_pct']-baseline) for r in rows),
           covered=sum(r['covered'] for r in rows),
           integrity_pass=sum(r['integrity'] for r in rows),
           ceiling_failures=sum(r['actual_bytes']>r['ceiling_bytes'] for r in rows),
           min_ceiling_slack=min(r['ceiling_bytes']-r['actual_bytes'] for r in rows),
           max_ceiling_slack=max(r['ceiling_bytes']-r['actual_bytes'] for r in rows),
           emitted_bits=bits,shadow_gain_bits=cal)
    for tag in ['fast','score']:
        e=[r[tag+'_err_pp'] for r in rows]
        v[tag]=dict(mae_pp=mean(e),max_pp=max(e),rmse_pp=math.sqrt(mean(x*x for x in e)),
                    median_speedup=median(r[tag+'_speedup'] for r in rows),
                    mae_bytes=mean(abs(r[tag+'_err_bytes']) for r in rows),
                    max_bytes=max(abs(r[tag+'_err_bytes']) for r in rows))
    for g in ('35','40'):
        decisions=[r for r in rows if r['fast_'+g]!='uncertain']
        v['target_'+g]=dict(hits=sum(r['actual_'+g] for r in rows),abstentions=len(rows)-len(decisions),
             correct=sum((r['fast_'+g]=='likely')==r['actual_'+g] for r in decisions))
    z=v['fast'];v['fast_pass']=z['mae_pp']<=2.5 and z['max_pp']<=7 and z['mae_pp']<v['baseline_mae'] and z['median_speedup']>=3
    v['score_pass']=v['score']['max_pp']<=.02 and v['ceiling_failures']==0
    v['gate_pass']=v['fast_pass'] and v['score_pass'] and v['integrity_pass']==len(rows)
    return rows,v

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--predictions',type=Path,default=HERE/'forecasts.json')
    cli.add_argument('--actuals',type=Path,default=HERE/'actuals.json')
    cli.add_argument('--digest')
    args=cli.parse_args()
    rows,v=evaluate(args.predictions,args.actuals,args.digest)
    print(json.dumps(v,indent=2))
    if not v['gate_pass']:raise SystemExit(1)
