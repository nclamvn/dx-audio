"""One fresh encoder and decoder process per file, single threaded."""
import argparse
import csv
import hashlib
import json
import os
import resource
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = "4255db6e7e48be8aa579c1ef1709ab67268ecb0591b37728fa09227a964f962e"
BINARY = HERE / "build/dxj"

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def panel(src):
    data = (HERE / "panel.json").read_bytes()
    check(sha(data)==MANIFEST, "panel")
    rows = json.loads(data)
    for row in rows:
        b = (src / (row["id"]+".jpg")).read_bytes()
        check(sha(b)==row["jpeg_sha256"] and len(b)==row["size"], row["id"])
    return rows

def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime

def run(args, cwd):
    t = cpu()
    result = subprocess.run(args,check=True,capture_output=True,text=True,cwd=cwd,timeout=600)
    return result, round(cpu()-t,6)

def save(path, rows):
    with path.open("x",newline="") as f:
        w = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def worker(job):
    source, out, row = job
    name = row["id"]
    src = source / (name+".jpg")
    cwd = out / name
    cwd.mkdir()
    result = dict(id=name, panel=row["panel"], original=row["size"])
    times = dict(id=name)
    for mode in ["pack","flat"]:
        packet = cwd / (mode+".dxj")
        p, enc = run([BINARY,mode,src,packet],cwd)
        tag, scan, side, coded, size = map(int,p.stdout.split())
        check(tag in (0,2 if mode=="pack" else 1), name)
        check(size==packet.stat().st_size==60+side+coded, name)
        if mode=="pack":
            result.update(supported=int(tag!=0),scan=scan,side=side)
        else:
            check((int(tag!=0),scan,side)==(result["supported"],result["scan"],result["side"]), name)
        # Reader gets only the packet path and the destination.
        restored = cwd / (mode+".jpg")
        _, dec = run([BINARY,"unpack",packet,restored],cwd)
        check(sha(restored.read_bytes())==row["jpeg_sha256"], name)
        subprocess.run(["cmp","--",src,restored], check=True)
        restored.unlink()
        result.update({mode+"_coded":coded,mode+"_bytes":size,mode+"_kept":min(row["size"],size),
                       mode+"_sha256":sha(packet.read_bytes()),mode+"_cmp":0})
        times.update({mode+"_enc":enc,mode+"_dec":dec})
    print(name,"OK",flush=True)
    return result,times

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args = parser.parse_args()
    data, out = args.data.resolve(),args.output.resolve()
    rows = panel(data)
    out.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(args.jobs) as pool:
        result = list(pool.map(worker,[(data,out,r) for r in rows]))
    save(out/"dx.csv",[x for x,_ in result])
    save(out/"cpu.csv",[t for _,t in result])

if __name__=="__main__":
    main()
