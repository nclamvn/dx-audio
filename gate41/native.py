"""Compare two native programs with identical process and I/O boundaries."""
import argparse
import csv
from pathlib import Path
import subprocess
from concurrent.futures import ProcessPoolExecutor
from bench import HERE, BINARY, check, panel, run, save, sha

def worker(job):
    data, out, item, dx, jxl = job
    name = item["id"]
    check(name==dx["id"]==jxl["id"],name)
    raw = data / (name+".jpg")
    result = dict(id=name)
    folder = out / name
    folder.mkdir()
    for key, exe, expected in [("pack",BINARY,dx["pack_sha256"]),
                               ("jxl",HERE/"build/reference",jxl["jxl_sha256"])]:
        coded = folder / (key+".bin")
        restored = folder / (key+".jpg")
        _, enc = run([exe,"pack",raw,coded],folder)
        check(sha(coded.read_bytes())==expected,(key,name,"archive"))
        _, dec = run([exe,"unpack",coded,restored],folder)
        check(sha(restored.read_bytes())==item["jpeg_sha256"],(key,name,"reconstruction"))
        subprocess.run(["cmp","--",raw,restored],check=True)
        restored.unlink()
        result.update({key+"_enc":enc,key+"_dec":dec,key+"_identical":1})
    print(name,"verified",flush=True)
    return result

if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for p in ("data","dx_csv","baseline_csv","output"):
        cli.add_argument(p,type=Path)
    args = cli.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    with args.dx_csv.open() as a, args.baseline_csv.open() as b:
        jobs = [(args.data.resolve(),out,item,dx,jxl) for item,dx,jxl in
                zip(panel(args.data),csv.DictReader(a),csv.DictReader(b),strict=True)]
    with ProcessPoolExecutor(2) as pool:
        rows = list(pool.map(worker,jobs))
    save(out/"native.csv",rows)
