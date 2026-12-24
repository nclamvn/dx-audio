"""Post hoc file-level bound for the six measured archives. It never changes the gate."""
from collections import Counter
import argparse,json
import audit,costs
from inputs import need,HERE

def analyze(rs,forecasts):
    # Score the smallest observed *whole archive* for each song. No per-frame switching.
    picks=[]
    for r in rs:
        b=min(r[k]for k in audit.ORDER)
        names=[k for k in audit.ORDER if r[k]==b]
        picks.append(dict(id=r['id'],smallest=b,models=names,additional_bytes=r['V34']-b))
    a=sum(r['V2']for r in rs)
    z=sum(r['V34']for r in rs)
    best=sum(p['smallest']for p in picks)
    target=97*a//100
    # Gap per decision assumes no other cost changes.
    counts=Counter()
    for q in forecasts:
        for tag,entry in q['budget']['ledger'].items():
            mode,channel,event=costs.canonical(tag).split('_')
            if channel=='1':counts[event]+=entry['events']
    gap=8*max(z-target,0)
    return dict(files=picks,minimum_sum=best,additional_bytes=z-best,
                savings_from_v2=audit.diff(a,best),gap_after_selection=best-target,
                required_bits=gap,second_channel_events=dict(counts),
                bits_per_second_channel_decision=gap/sum(counts.values()),
                bits_per_sign_only=gap/counts['sign'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    obs=audit.evidence()
    s=analyze(audit.rows(obs),obs['forecast'])
    path=HERE/'sensitivity.json'
    if a.write:path.write_text(json.dumps(s,indent=2)+'\n')
    else:need(audit.read(path)==s,'selection result')
    print(json.dumps(s,indent=2))
