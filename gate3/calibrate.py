"""Fit a median signed bias and max absolute residual on the original ten CC0 tracks."""
import json, statistics, csv, sys
from pathlib import Path
from probe import read_log,raw_estimate,measure,HERE,sha

def fit(logs=None,inputs=None):
    errors=[];reference=[]
    with (HERE.parent/'benchmark/results.csv').open() as f:
        for r in csv.DictReader(f):
            if r['method']!='V2':continue
            if logs:
                g,m=read_log((logs/(r['id']+'.fast.log')).read_text())
            else:
                b=(inputs/(r['id']+'.mp3')).read_bytes()
                if sha(b)!=r['sha256']:raise ValueError(r['id'])
                g,m,_,_=measure(b,'fast')
            n=int(r['input_bytes']);size=int(r['stored_bytes'])
            errors.append(100*(raw_estimate(g,m)-size)/n)
            reference.append(100*(1-size/n))
    bias=statistics.median(errors)
    return dict(bias_pp=round(bias,8),radius_pp=round(max(abs(e-bias) for e in errors),6)+.001,
                constant_reduction_pct=round(statistics.mean(reference),8),files=len(reference))
if __name__=='__main__':print(json.dumps(fit(inputs=Path(sys.argv[1])),indent=2))
