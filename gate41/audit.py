"""Recompute release decisions using only the signed-off tables."""
import csv
import json
import math
import statistics
import sys
from bench import check, HERE, sha, MANIFEST

def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))

def percent(a,b):
    return round((1-a/b)*100,6)

def summary(rows):
    def total(key):
        return sum(int(r[key]) for r in rows)
    src, dx, flat, jxl, z = map(total,("original","pack_kept","flat_kept","jxl_kept","zstd_kept"))
    supported = total("supported")
    scan = total("scan")
    coded = sum(int(x["pack_coded"]) for x in rows if int(x["supported"]))
    return dict(files=len(rows), supported=supported, original=src, pack=dx,
                flat=flat, jxl=jxl, zstd=z, zstd_before_bypass=total("zstd_bytes"),
                saved_bytes=src-dx, saved_pct=percent(dx,src), gain_vs_jxl_pct=percent(dx,jxl),
                wins_vs_jxl=sum(int(x["pack_kept"])<int(x["jxl_kept"]) for x in rows),
                spatial_gain_bytes=flat-dx, spatial_gain_pct=percent(dx,flat),
                original_scan=scan, coded_scan=coded, scan_saving=scan-coded,
                saved_outside_scan=src-dx-(scan-coded),
                coverage_pass=supported*10>=9*len(rows),
                value_pass=10*dx<=9*src and dx<z and 100*dx<=99*flat,
                competitive_pass=dx<jxl and total("jxl_cmp")==0)

def audit():
    raw = (HERE/"panel.json").read_bytes()
    check(sha(raw)==MANIFEST, "wrong dataset")
    inputs = json.loads(raw)
    rows = []
    for a,b,c in zip(inputs,read("dx.csv"),read("baselines.csv"),strict=True):
        check(a["id"]==b["id"]==c["id"] and a["panel"]==b["panel"],"wrong order")
        r = dict(b,**{k:v for k,v in c.items() if k!="id"})
        n = a["size"]
        check(int(r["original"])==n and r["supported"] in ("1","0"),a["id"])
        for key in ("pack","flat","jxl","zstd"):
            size = int(r[key+"_bytes"])
            check(size>0 and int(r[key+"_kept"])==min(size,n),key)
            check(r[key+"_cmp"]=="0" and len(bytes.fromhex(r[key+"_sha256"]))==32,key)
            if key in ("pack","flat"):
                check(size==60+int(r["side"])+int(r[key+"_coded"]),key)
        rows.append(r)
    panels = [summary([r for r in rows if r["panel"]==s]) for s in ("kodak","exif")]
    check([x["files"] for x in panels]==[24,15],"counts")
    extra = read("sensitivity.csv")
    check([r["id"] for r in extra]==[r["id"] for r in inputs[3:24:4]],"sensitivity order")
    check(all(r["dxj_cmp"]==r["jxl_cmp"]=="0" for r in extra),"sensitivity mismatch")
    x,y,z = [sum(int(r[k]) for r in extra) for k in ("original","dxj_bytes","jxl_bytes")]
    times = []
    for j in range(1,4):
        t = read("native"+str(j)+".csv")
        for item, obs in zip(inputs,t,strict=True):
            check(item["id"]==obs["id"] and obs["pack_identical"]==obs["jxl_identical"]=="1","native")
        sec = {k:round(sum(float(r[k]) for r in t),6) for k in ("pack_enc","pack_dec","jxl_enc","jxl_dec")}
        check(all(math.isfinite(v) and v>0 for v in sec.values()),"timing")
        times.append(sec)
    med = {k:statistics.median(r[k] for r in times) for k in times[0]}
    ratios = {k:round(med["pack_"+k]/med["jxl_"+k],4) for k in ("enc","dec")}
    return dict(gate="4.1", locked_files=len(rows), byte_mismatches=0,
                kodak=panels[0],exif=panels[1],all=summary(rows),
                exploratory=dict(files=len(extra),original=x,pack=y,jxl=z,
                                 saved_pct=percent(y,x),gain_vs_jxl_pct=percent(y,z)),
                native_cpu_s=times,median_cpu_s=med,ratio_to_jxl=ratios,
                decisions={k:all(p[k] for p in panels)
                           for k in ("coverage_pass","value_pass","competitive_pass")})

if __name__=="__main__":
    result = json.dumps(audit(),indent=2)+"\n"
    if "--check" in sys.argv:
        check(result==(HERE/"summary.json").read_text(),"summary changed")
        print("PASS 39 main files, 6 exploratory, 3 native CPU runs")
    else:
        print(result,end="")
