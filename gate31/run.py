"""Run each stage separately, using a fresh destination. Python 3.9+."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from v2 import codec as v2
def digest(b):return hashlib.sha256(b).hexdigest()
def run(t):
    k=t['id'];path=args.inputs/(k+'.mp3');raw=path.read_bytes()
    if digest(raw)!=t['sha256'] or len(raw)!=t['bytes']:raise ValueError(k)
    m=args.mode
    if m=='preflight':
        from codec31 import estimate
        return dict(id=k,**estimate(raw,7))
    mod=v2
    if m!='V2':
        import codec31 as mod
    start=time.perf_counter()
    blob=v2.encode(raw)[0] if m=='V2' else mod.encode(raw,{'C':1,'T':2,'D':4,'CTD':7}[m])
    enc=time.perf_counter()-start
    start=time.perf_counter()
    back=subprocess.run([sys.executable,str(mod.__file__),'decode-stdin'],input=blob,capture_output=True,timeout=1200,check=True).stdout
    dec=time.perf_counter()-start
    diff=abs(len(raw)-len(back))+sum(x!=y for x,y in zip(raw,back))
    if diff or digest(back)!=t['sha256']:raise ValueError(k)
    subprocess.run(['cmp',str(path),'-'],input=back,check=True)
    print(k,m,len(raw),len(blob),diff,flush=True)
    return dict(id=k,input_bytes=len(raw),stored_bytes=len(blob),sha256=digest(raw),archive_sha256=digest(blob),
                restored_sha256=digest(back),restored_bytes=len(back),different_bytes=diff,encode_s=round(enc,5),decode_s=round(dec,5))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('mode',choices=['V2','C','T','D','preflight','CTD'])
    p.add_argument('--jobs',type=int,default=4)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    dest=args.out/(args.mode+'.json')
    if dest.exists():raise FileExistsError(dest)
    if args.mode=='CTD' and not (args.out/'preflight.json').is_file():raise ValueError('Forecast first')
    docs=json.loads((HERE/'holdout.json').read_text())
    with ThreadPoolExecutor(args.jobs) as pool:
        rows=list(pool.map(run,sorted(docs,key=lambda x:-x['bytes'])))
    with dest.open('x') as f:json.dump(rows,f,indent=2);f.write('\n')
    print(args.mode,digest(dest.read_bytes()),flush=True)
