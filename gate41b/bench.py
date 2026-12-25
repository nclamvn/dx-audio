"""One executable per invocation. Always verify in another process, plus SHA-256."""
import argparse
import csv
import hashlib
import resource
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

MANIFEST = "80550cfe6a4c3f7d4a0ee0c6c9e226fd49545e6338a9d5257056afcf891e8bab"

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def cpu():
    s = resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime+s.ru_stime

def command(root, name, encode, src, dst):
    binary = root/"bin"
    if name=="brunsli":
        cmd = [binary/("cbrunsli" if encode else "dbrunsli")]
    elif name=="lepton":
        cmd = [binary/"lepton","-singlethread"]
    else:
        cmd = [binary/name,"pack" if encode else "unpack"]
    t = cpu()
    result = subprocess.run(cmd+[src,dst],cwd=dst.parent,capture_output=True,timeout=180)
    return result,round(cpu()-t,6)

def verify(root,name,raw,coded,out,expected):
    process,sec = command(root,name,False,coded,out)
    check(process.returncode==0 and sha(out)==expected,(name,raw.name,process.stderr[-180:]))
    subprocess.run(["cmp","--",raw,out],check=True)
    out.unlink()
    return sec

def work(job):
    root,folder,name,item = job
    key = item["id"]
    raw = root/"data"/(key+".jpg")
    check(sha(raw)==item["hash"],key)
    tmp = folder/key
    tmp.mkdir()
    packet = tmp/(key+".bin")
    restored = tmp/"restored.jpg"
    p,enc = command(root,name,True,raw,packet)
    n = int(item["size"])
    stats = dict(id=key,size=0,kept=n,mode=-1,archive="",enc=enc,dec=0,cmp=-1)
    if p.returncode or not packet.exists():
        check(name!="dxj",(name,key,p.stderr[-180:]))
        (tmp/"failure.txt").write_bytes(p.stderr)
        print(name,key,"encoder refused",p.returncode,flush=True)
        return stats
    size = packet.stat().st_size
    mode = int(p.stdout.split()[0]) if name=="dxj" else 1
    check(mode in [0,1,2] and size>0,"empty archive")
    dec = verify(root,name,raw,packet,restored,item["hash"])
    stats.update(size=size,kept=min(n,size),mode=mode,archive=sha(packet),dec=dec,cmp=0)
    return stats

def paired(job):
    root,folder,item,baseline,dx = job
    key = item["id"]
    raw = root/"data"/(key+".jpg")
    times = dict(id=key)
    check(baseline["id"]==dx["id"]==key and sha(raw)==item["hash"],"source mismatch")
    packets = {}
    for name,record in [("jxl",baseline),("dxj",dx)]:
        if int(record["cmp"])!=0:
            return dict(id=key,jxl1=0,dxj1=0,jxl2=0,dxj2=0,jxl3=0,dxj3=0)
        p = root/name/key/(key+".bin")
        check(sha(p)==record["archive"],"packet mismatch")
        packets[name] = p
    for j in (1,2,3):
        order = ("jxl","dxj") if (j+int(key))%2 else ("dxj","jxl")
        for name in order:
            times[name+str(j)] = verify(root,name,raw,packets[name],folder/(key+".jpg"),item["hash"])
    return times

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("name",choices=["jxl","lepton","brunsli","dxj","paired"])
    cli.add_argument("--jobs",type=int,default=2)
    a = cli.parse_args()
    root = a.root.resolve()
    folder = root/a.name
    folder.mkdir(exist_ok=False)
    path = root/"data/panel.csv"
    check(sha(path)==MANIFEST,"manifest mismatch")
    items = read(path)
    if a.name=="paired":
        fn = paired
        jobs = [(root,folder,*r) for r in zip(items,read(root/"jxl/results.csv"),read(root/"dxj/results.csv"),strict=True)]
    else:
        fn = work
        jobs = [(root,folder,a.name,x) for x in items]
    with (folder/"results.csv").open("x",newline="") as f, ProcessPoolExecutor(a.jobs) as pool:
        for j,row in enumerate(pool.map(fn,jobs),1):
            if j==1:
                writer = csv.DictWriter(f,list(row),lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            if j%50==0:
                print(a.name,j,"processed",flush=True)
