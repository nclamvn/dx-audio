"""Verify the published tables and recompute all locked decisions."""
import json
import math
import statistics
import sys
from pathlib import Path
from bench import check, read, sha, MANIFEST

HERE = Path(__file__).resolve().parent
R = HERE/"results"
METHODS = ("dxj","jxl","lepton","brunsli")

def pct(n,d):
    return round(100*(1-n/d),6)

def audit():
    check(sha(R/"panel.csv")==MANIFEST,"panel")
    src = read(R/"panel.csv")
    check(len(src)==len({r["hash"] for r in src})==1000,"input count")
    check([r["source"] for r in src]==["bsds"]*500+["inet"]*500,"panels")
    a = {k:read(R/(k+".csv")) for k in METHODS}
    t = read(R/"paired.csv")
    for i,rows in enumerate(zip(src,t,*a.values(),strict=True)):
        img, times, *records = rows
        check(all(item["id"]==str(i).zfill(4) for item in rows),"order")
        n = int(img["size"])
        for key,row in zip(METHODS,records,strict=True):
            size, kept = int(row["size"]),int(row["kept"])
            if row["cmp"]=="-1":
                check(key!="dxj" and size==0 and kept==n and not row["archive"],"failed encoder")
                continue
            check(row["cmp"]=="0" and size>0 and kept==min(size,n),key)
            check(len(bytes.fromhex(row["archive"]))==32,"archive hash")
            check(row["mode"] in (("0","2") if key=="dxj" else ("1",)),"mode")
            check(all(math.isfinite(float(row[k])) and float(row[k])>0 for k in ("enc","dec")),"CPU")
        eligible = records[1]["cmp"]=="0"
        for k in ("dxj","jxl"):
            for j in (1,2,3):
                s = float(times[k+str(j)])
                check(math.isfinite(s) and (s>0 if eligible else s==0),"timed pair")
    def group(ids):
        ids = list(ids)
        n = sum(int(src[i]["size"]) for i in ids)
        def size(k,i):
            return int(a[k][i]["kept"])
        def amounts(k):
            rows = [a[k][i] for i in ids]
            accepted = [r for r in rows if r["cmp"]=="0"]
            kept = sum(int(r["kept"]) for r in rows)
            return dict(verified=len(accepted),raw_bytes_accepted=sum(int(r["size"]) for r in accepted),
                        kept=kept,saved_pct=pct(kept,n),
                        original_retained=sum(int(src[i]["size"])==size(k,i) for i in ids),
                        rejected=[r["id"] for r in rows if r["cmp"]!="0"],
                        enc_s=round(sum(float(r["enc"]) for r in accepted),6),
                        dec_s=round(sum(float(r["dec"]) for r in accepted),6))
        data = {k:amounts(k) for k in METHODS}
        for k in METHODS[1:]:
            both = [i for i in ids if a[k][i]["cmp"]=="0"]
            dx = sum(size("dxj",i) for i in both)
            ref = sum(size(k,i) for i in both)
            data[k].update(dx_smaller=sum(size("dxj",i)<size(k,i) for i in both),
                           ties=sum(size("dxj",i)==size(k,i) for i in both),common_n=len(both),
                           common_dx=dx,common_ref=ref,common_advantage_pct=pct(dx,ref),
                           advantage_pct=pct(data["dxj"]["kept"],data[k]["kept"]))
        valid = [i for i in ids if a["jxl"][i]["cmp"]=="0"]
        samples = {k:[round(sum(float(t[i][k+str(j)]) for i in valid),6) for j in (1,2,3)]
                   for k in ("dxj","jxl")}
        md = {k:statistics.median(v) for k,v in samples.items()}
        return dict(count=len(ids),input_bytes=n,
                    coded=sum(a["dxj"][i]["mode"]=="2" for i in ids),
                    **data,paired_n=len(valid),dec_cpu_s=samples,median_s=md,
                    ratio=round(md["dxj"]/md["jxl"],6))
    all_files = group(range(1000))
    dx,jxl = all_files["dxj"],all_files["jxl"]
    med = all_files["median_s"]
    decisions = dict(independent_inputs=all_files["count"]==1000,
                     comparators=all(all_files[k]["verified"]>0 for k in ("lepton","brunsli")),
                     space=(100*dx["kept"]<=95*jxl["kept"] and
                            100*jxl["common_dx"]<=95*jxl["common_ref"]),
                     decode_cpu=med["dxj"]<5*med["jxl"],
                     exact_and_coverage=dx["verified"]==1000 and all_files["coded"]>=990)
    return dict(gate="4.1b",verdict="PASS" if all(decisions.values()) else "FAIL",
                decisions=decisions,overall=all_files,bsds=group(range(500)),inet=group(range(500,1000)))

if __name__=="__main__":
    text = json.dumps(audit(),indent=2)+"\n"
    if "--check" in sys.argv:
        check(text==(HERE/"summary.json").read_text(),"summary changed")
        print("Tables verified. Verdict",json.loads(text)["verdict"])
    else:
        print(text,end="")
