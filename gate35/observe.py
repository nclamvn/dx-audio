"""Read or reproduce frozen V3.3 streams and collect observations on the decoder only."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,os,sys,hashlib,argparse,subprocess,math
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'gate33'))
import codec33 as v33

def check(x,k):
    if not x:raise ValueError(k)

def read(path):return json.loads(path.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def save(path,value):
    with path.open('x')as out:out.write(json.dumps(value,indent=2,ensure_ascii=False)+'\n')

def records():
    a=read(H.parent/'gate34/panel.json')
    b=read(H/'transfer.json')
    ref=read(H.parent/'gate34/V33.json')
    check(len(a)==len(ref)==10 and len(b)==8,'panels')
    check(len({r['sha256']for r in a+b})==18,'duplicate')
    for r,t in zip(a,ref):
        check(r['id']==t['id']and r['sha256']==t['source'],'alignment')
    return [(r,t['V33'])for r,t in zip(a,ref)]+[(r,None)for r in b]

def job(args):
    item,history,src,older,out=args
    k=item['id']
    song=src/(k+'.mp3')
    raw=song.read_bytes()
    check(len(raw)==item['bytes'] and sha(raw)==item['sha256'],k)
    target=out/(k+'.json')
    if target.exists():
        z=read(target)
        check(z['input']==sha(raw)and z['trace']==hashlib.file_digest((out/(k+'.trace')).open('rb'),'sha256').hexdigest(),'resume')
        return z
    archive=older/(k+'.V33.bin') if history and older else out/(k+'.dx33')
    if not archive.exists():
        check(not (history and older),'absent archived input')
        b=v33.encode(raw)
        with archive.open('xb')as f:f.write(b)
    else:b=archive.read_bytes()
    if history:check(len(b)==history['bytes']and sha(b)==history['archive'],'reproduction')
    magic,version,mask,n,origin,h=v33.header.unpack_from(b)
    payload=b[v33.header.size:]
    check((magic,version,mask,n,origin.hex())==(b'DX33',1,44,len(raw),sha(raw)),'header')
    check(sha(bytes((1,44))+payload)==h.hex(),'payload')
    trace=out/(k+'.trace')
    tmp=out/(k+'.tmp')
    env=dict(os.environ,DX32_MODE='6',DX33_MODE='44',DX35_OUT=str(tmp.resolve()))
    env.pop('DX31_SCORE',None)
    p=subprocess.run([H/'build/observe','-np','-'],input=payload,capture_output=True,env=env,timeout=1800)
    check(p.returncode==0,(k,p.returncode,p.stderr[-300:]))
    check(len(p.stdout)==len(raw)and sha(p.stdout)==sha(raw)and p.stdout==raw,k)
    subprocess.run(['cmp',song,'-'],input=p.stdout,check=True)
    lines=p.stderr.splitlines()
    def get(tag):
        hit=[a.split()[1:]for a in lines if a.startswith(tag)]
        check(len(hit)==1,tag)
        return hit[0]
    granules,coeff,events,bits=get(b'OBS35 ')
    all_events,all_bits,peak,total=get(b'ALL35 ')
    check(tmp.stat().st_size==4*(int(granules)+int(coeff)+int(events)),'trace length')
    tmp.rename(trace)
    with trace.open('rb')as f:trace_hash=hashlib.file_digest(f,'sha256').hexdigest()
    r=dict(id=k,input=sha(raw),restored=sha(p.stdout),mp3=len(raw),v33=len(b),archive=sha(b),
           trace=trace_hash,cmp=0,different_bytes=0,granule_channels=int(granules),
           coefficients=int(coeff),events=int(events),bits=float(bits),
           all_events=int(all_events),all_bits=float(all_bits),scale_sum=int(total),peak=int(peak))
    save(target,r)
    print(k,'OK',r['v33'],r['coefficients'],r['events'],flush=True)
    return r

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ('primary','transfer','out'):cli.add_argument(n,type=Path)
    cli.add_argument('--archives',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    a=cli.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    tasks=[(item,history,a.primary if history else a.transfer,a.archives,a.out) for item,history in records()]
    with ProcessPoolExecutor(a.jobs)as pool:save(a.out/'observed.json',list(pool.map(job,tasks)))
