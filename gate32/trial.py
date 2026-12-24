"""Rebuild and audit the V3.2 validation stages on trusted MP3s."""
from pathlib import Path
import sys,os,json,hashlib,subprocess,resource,time,argparse
from concurrent.futures import ProcessPoolExecutor
import codec32 as new
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v2'))
import codec as v2
sys.path.insert(0,str(HERE.parent/'gate31b'))
import experiment as old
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
def make_e(b):
    z,_=old.raw(b,7,3)
    return old.wrap(b,z,'candidate',3)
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
        order=['V2','V32'][::1 if index%2==0 else -1]
    elif stage=='reference':order=['E']
    elif stage=='ablation':order=['raw38']
    else:raise ValueError(stage)
    r['order']=order
    for name in order:
        enc,dec={'V2':(lambda x:v2.encode(x)[0],v2.unpack),'V32':(new.encode,new.decode),'E':(make_e,old.unpack),'raw38':(lambda x:new.encode(x,38),new.decode)}[name]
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
    # Long inputs first. Direction of each pair stays fixed by manifest index.
    work=sorted([(stage,item,src,out,i) for i,item in enumerate(items)],key=lambda a:-float(a[1]['duration']))
    with ProcessPoolExecutor(n) as pool: rows=list(pool.map(task,work))
    rows.sort(key=lambda r:r['index'])
    save(out/(stage+'.json'),rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['forecast','paired','reference','ablation'])
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,choices=range(1,9),default=8)
    a=p.parse_args()
    batch(a.stage,read(HERE/'holdout.json'),a.src,a.out,a.jobs)
