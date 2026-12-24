"""Compare a re-run against frozen streams. Recompute speed with the new timings."""
import sys,argparse
from audit import *
def verify(path):
    baseline=stages()
    actual=dict(baseline)
    for name in ('paired','reference','ablation','forecast','development','trace'):
        actual[name]=load(path/(name+'.json'))
    stats,_=inspect(actual)
    for stage in ('paired','reference','ablation'):
        for a,b in zip(actual[stage],baseline[stage],strict=True):
            for k in b['order']:
                for f in ('bytes','archive','restored','different_bytes','length','cmp'):
                    must(a[k][f]==b[k][f],(stage,b['id'],k,f))
                stream=path/(b['id']+'.'+k+'.bin')
                if stream.is_file():
                    must(hashlib.sha256(stream.read_bytes()).hexdigest()==b[k]['archive'],str(stream))
    for a,b in zip(actual['forecast'],baseline['forecast'],strict=True):
        for k in ('predicted_bytes','ceiling_bytes'):
            must(a['forecast'][k]==b['forecast'][k],(b['id'],k))
    for group in ('development','trace'):
        must(actual[group]==baseline[group],group)
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',type=Path)
    s=verify(p.parse_args().runs)
    print('Streams and estimates match. Gate on this machine:',s['status'],s['checks'])
