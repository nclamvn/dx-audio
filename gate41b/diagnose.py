"""Exploratory analysis only. Never changes the locked verdict."""
import json
import statistics
from audit import R, pct
from bench import read, check


def diagnose():
    files,dx,jxl = [read(R/(name+".csv")) for name in ("panel","dxj","jxl")]
    common = [(int(a["size"]),int(b["kept"]),int(c["kept"])) for a,b,c in
              zip(files,dx,jxl,strict=True) if c["cmp"]=="0"]
    bins = []
    for start,end in [(0,50000),(50000,100000),(100000,200000),(200000,10**10)]:
        items = [(x,y) for n,x,y in common if start<=n<end]
        x = sum(i for i,j in items)
        y = sum(j for i,j in items)
        bins.append(dict(min_bytes=start,files=len(items),dxj=x,jxl=y,
                         advantage_pct=pct(x,y),distance_bytes=round(x-.95*y,2)))
    losses = [x-y for _,x,y in common if x>y]
    gap = sum(x for _,x,y in common)-sum(y for _,x,y in common)*95//100
    cmp = read(R/"compare.csv")
    times = read(R/"serial.csv")
    for a,b,c,d,e in zip(files[5::10],dx[5::10],jxl[5::10],cmp,times,strict=True):
        check(a["id"]==b["id"]==c["id"]==d["id"]==e["id"],"sample")
        check(b["archive"]==d["gate41b_sha256"] and c["cmp"]=="0" and
              b["size"]==d["gate41b"] and c["kept"]==d["jxl"],"samples")
    old,new,base = [sum(int(r[k]) for r in cmp) for k in ("gate41","gate41b","jxl")]
    ts = {k:[round(sum(float(t[k+str(j)]) for t in times),6) for j in (1,2,3)]
          for k in ("dxj","jxl")}
    return dict(bins=bins, losses=len(losses),total_lost_bytes=sum(losses),
                gap_after_matching_losses=gap-sum(losses),
                gap_share_over_100k_pct=round(100*sum(d["distance_bytes"] for d in bins[2:])/gap,2),
                sample=dict(files=len(cmp),old=old,new=new,jxl=base,
                            old_gain_pct=pct(old,base),new_gain_pct=pct(new,base),
                            serial_cpu=ts,ratio=round(statistics.median(ts["dxj"])/
                                                      statistics.median(ts["jxl"]),6)))

if __name__=="__main__":
    print(json.dumps(diagnose(),indent=2))
