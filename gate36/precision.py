"""Post-lock sensitivity. No symbol or stream is written. Python 3.11+."""
from collections import Counter
import struct
from audit import *
def histogram(root,z):
    p=root/(z['id']+'.trace')
    check(digest(p)==z['trace'],'trace hash')
    hist=Counter()
    with p.open('rb')as f:
        while buf:=f.read(32*65536):
            hist.update(n for n, in struct.iter_unpack('<12xH18x',buf))
    check(sum(hist.values())==sum(z['fields'][k]['symbols']for k in names[1:]),'coverage')
    check(2<=min(hist)and max(hist)<=289,'alphabet')
    return hist
def penalty(hist,scale=65536):
    # Reserve one count per symbol and floor the remainder. Residual
    # counts may be assigned to any predetermined label.
    return sum(-n*math.log2(1-int(k)/scale)for k,n in hist.items())
def estimate(m,hs):
    if 'groups'in m:tag=m['groups']['tags']['causal']
    else:tag=m['tags']
    loss=penalty(hs)
    return dict(q16_worst_bits=loss,net_after_q16=m['net']-loss,margin_after_q16=m['excess']-loss,
          tag_gain_needed_pct=100*(m['hurdle']-m['net']+tag)/tag if tag>0 else None)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('traces',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    obs=read(H/'observed.json')
    hist={z['id']:dict(sorted(histogram(a.traces,z).items()))for z in obs}
    write(a.out,hist)
