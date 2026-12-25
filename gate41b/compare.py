"""After-lock diagnosis. Re-run V4.1 and V4.1b on IDs 0005,0015,...,0995."""
import argparse
import csv
import subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from bench import read, check, sha, MANIFEST

def compare(job):
    root, repo, out, row, current, base = job
    name = row["id"]
    src = root/"data"/(name+".jpg")
    check(name==base["id"]==current["id"] and sha(src)==row["hash"],name)
    result = dict(id=name,source=row["source"],original=row["size"],jxl=base["kept"])
    for v in ["gate41","gate41b"]:
        binary = repo/v/"build/dxj"
        packet = out/(name+v+".bin")
        restored = out/(name+v+".jpg")
        p = subprocess.run([binary,"pack",src,packet],capture_output=True,check=True)
        check(p.stdout.split()[0]==b"2",name)
        subprocess.run([binary,"unpack",packet,restored],check=True)
        subprocess.run(["cmp","--",src,restored],check=True)
        check(sha(restored)==row["hash"],name)
        if v=="gate41b":
            check(sha(packet)==current["archive"],name)
        result[v] = packet.stat().st_size
        result[v+"_sha256"] = sha(packet)
        restored.unlink()
    print(name,flush=True)
    return result

if __name__=="__main__":
    cli = argparse.ArgumentParser()
    for k in ["root","repo","out"]:
        cli.add_argument(k,type=Path)
    a = cli.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    tables = a.root/"data/panel.csv",a.root/"dxj/results.csv",a.root/"jxl/results.csv"
    check(sha(tables[0])==MANIFEST,"manifest")
    jobs = [(a.root,a.repo,a.out,*r) for r in zip(*(read(p)[5::10] for p in tables),strict=True)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(compare,jobs))
    with (a.out/"compare.csv").open("x",newline="") as f:
        writer = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
