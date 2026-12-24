"""Rebuild and audit the V3.3 validation stages on trusted MP3s."""
from pathlib import Path
import sys,os,json,hashlib,subprocess,resource,time,argparse
from concurrent.futures import ProcessPoolExecutor
import codec33 as new
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v2'))
import codec as v2
sys.path.insert(0,str(HERE.parent/'gate32'))
import codec32 as ref
def sha(b): return hashlib.sha256(b).hexdigest()
def read(path):return json.loads(path.read_bytes())
def save(path,r):
    with path.open('x') as f:
        json.dump(r,f,indent=2,ensure_ascii=False)
        f.write('\n')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime+time.process_time()
def timed(fn,data):
    t=cpu()
    w=time.perf_counter()
    result=fn(data)
    return result,dict(wall=round(time.perf_counter()-w,6),cpu=round(cpu()-t,6))
def task(params):
    stage,item,src,out,index=params
    k=item['id']
    path=src/(k+'.mp3')
    b=path.read_bytes()
    if sha(b)!=item['sha256'] or len(b)!=item['bytes']:raise ValueError(k)
    r=dict(id=k,index=index,source=sha(b),size=len(b))
    if stage=='forecast':
        r['forecast'],r['cost']=timed(new.estimate,b)
        save(out/(k+'.forecast.json'),r)
        print(k,'forecast',r['forecast']['predicted_bytes'],flush=True)
        return r
    if stage=='paired':
        q=read(out/(k+'.forecast.json'))
        if q['source']!=sha(b) or q['forecast']['mask']!=new.DEFAULT:raise ValueError(k)
        order=['V2','V33'][::1 if index%2==0 else -1]
    elif stage=='reference':order=['V32']
    elif stage=='forced':order=['fixed']
    elif stage=='dev':order=['V33','fixed']
    else:raise ValueError(stage)
    r['order']=order
    for name in order:
        enc,dec={'V2':(lambda x:v2.encode(x)[0],v2.unpack),'V33':(new.encode,new.decode),'V32':(ref.encode,ref.decode),'fixed':(lambda x:new.encode(x,new.FORCED),new.decode)}[name]
        z,t1=timed(enc,b)
        d,t2=timed(dec,z)
        ok=(len(d)==len(b) and sha(b)==sha(d) and d==b)
        if not ok:raise ValueError((k,name,'mismatch'))
        subprocess.run(['cmp',str(path),'-'],input=d,check=True)
        r[name]=dict(bytes=len(z),archive=sha(z),restored=sha(d),length=len(d),different_bytes=0,cmp=0,encode=t1,decode=t2)
        with (out/(k+'.'+name+'.bin')).open('xb') as f:f.write(z)
        print(k,name,len(z),t1,t2,flush=True)
    save(out/(k+'.'+stage+'.json'),r)
    return r
def batch(stage,items,src,out,n):
    out.mkdir(exist_ok=True,parents=True)
    if stage=='paired' and not (out/'forecast.json').is_file():raise ValueError('First run forecast')
    # Pair only V2 and V3.3 during the speed trial. Keep the controls separate.
    if stage=='controls':
        work=[(st,t,src,out,i)for i,t in enumerate(items) for st in ['reference','forced']]
    else:work=[(stage,t,src,out,i)for i,t in enumerate(items)]
    work.sort(key=lambda a:-a[1]['bytes'])
    with ProcessPoolExecutor(n) as pool: rows=list(pool.map(task,work))
    rows.sort(key=lambda r:r['index'])
    if stage=='controls':
        for st,name in [('reference','V32'),('forced','fixed')]:
            save(out/(st+'.json'),[r for r in rows if name in r])
    else:save(out/(stage+'.json'),rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['forecast','paired','reference','forced','dev','controls'])
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,choices=range(1,9),default=8)
    a=p.parse_args()
    items=read(HERE/'panel.json')
    if a.stage=='dev':items=sorted(read(HERE.parent/'gate31/holdout.json'),key=lambda t:t['bytes'])[:5]
    batch(a.stage,items,a.src,a.out,a.jobs)
