"""Exploratory only. Reuse every fourth scene with a denser JPEG configuration."""
import argparse
import io
import json
import subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from bench import HERE, BINARY, check, run, sha, save

def worker(args):
    item,root,out = args
    name = item["id"]
    folder = out / name
    folder.mkdir()
    png = (root/item["path"]).read_bytes()
    check(sha(png)==item["input_sha256"],name)
    raw = folder/"source.jpg"
    with Image.open(io.BytesIO(png)) as image:
        image.convert("RGB").save(raw,"JPEG",quality=95,subsampling=0,optimize=True,progressive=False)
    src = raw.read_bytes()
    row = dict(id=name,original=len(src),jpeg_sha256=sha(src))
    for key,binary in [("dxj",BINARY),("jxl",HERE/"build/reference")]:
        packet = folder/(key+".bin")
        restored = folder/(key+".jpg")
        result,_ = run([binary,"pack",raw,packet],folder)
        if key=="dxj":
            check(result.stdout.split()[0]=="2",name)
        run([binary,"unpack",packet,restored],folder)
        subprocess.run(["cmp","--",raw,restored],check=True)
        check(sha(restored.read_bytes())==row["jpeg_sha256"],name)
        row.update({key+"_bytes":packet.stat().st_size,key+"_cmp":0,key+"_sha256":sha(packet.read_bytes())})
    print(name,"OK",flush=True)
    return row

if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kodak",type=Path)
    p.add_argument("out",type=Path)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    rows = json.loads((HERE/"panel.json").read_bytes())[3:24:4]
    with ProcessPoolExecutor(2) as pool:
        result = list(pool.map(worker,[(r,args.kodak.resolve(),out) for r in rows]))
    save(out/"sensitivity.csv",result)
