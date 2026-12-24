"""Reproduce Gate V3.4 on local, trusted inputs. New run directories are recommended."""
import os,sys,json,hashlib,resource,time,argparse,subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import Queue
import codec34 as v34
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'gate33'),str(HERE.parent/'v2')]
import codec33 as v33
import codec as v2

def read(path):
    return json.loads(path.read_bytes())

def sha(b):
    return hashlib.sha256(b).hexdigest()

def save(path,value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,ensure_ascii=False)
        f.write('\n')

def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime+time.process_time()

def measure(f,x):
    a=cpu()
    b=time.perf_counter()
    y=f(x)
    return y,dict(cpu=round(cpu()-a,6),wall=round(time.perf_counter()-b,6))

def configure(queue):
    if queue is not None:
        os.sched_setaffinity(0,{queue.get()})

def modes():
    m=v34.DEFAULT
    return dict(V34=m,noPair=m&~9,noSplit=m&~2,neither=m&~11)

def task(arg):
    i,item,stage,src,out=arg
    k=item['id']
    path=src/(k+'.mp3')
    b=path.read_bytes()
    if sha(b)!=item['sha256'] or len(b)!=item['bytes']:raise ValueError(k)
    obs=dict(id=k,index=i,source=sha(b),bytes=len(b),stage=stage,
             affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else [])
    if stage=='forecast':
        obs['budget'],obs['cost']=measure(v34.estimate,b)
        print(k,'forecast',obs['budget']['predicted_bytes'],obs['cost'],flush=True)
    else:
        if stage=='paired':
            q=read(out/(k+'.forecast.json'))
            if q['source']!=sha(b) or q['budget']['mask']!=v34.DEFAULT:raise ValueError('forecast')
            names=['V2','V34'][::(-1 if i%2 else 1)]
        else:
            names=[stage]
        obs['order']=names
        for name in names:
            if name=='V2':enc,dec=(lambda s:v2.encode(s)[0]),v2.unpack
            elif name=='V33':enc,dec=v33.encode,v33.decode
            else:
                enc,dec=(lambda s:v34.encode(s,modes()[name])),v34.decode
            z,t=measure(enc,b)
            print(k,name,'packed',len(z),t,flush=True)
            y,w=measure(dec,z)
            if y!=b or len(y)!=len(b) or sha(y)!=sha(b):raise ValueError((name,k,'recovery'))
            subprocess.run(['cmp',str(path),'-'],input=y,check=True)
            obs[name]=dict(bytes=len(z),archive=sha(z),restored=sha(y),length=len(y),
                           different_bytes=0,cmp=0,encode=t,decode=w)
            with (out/(k+'.'+name+'.bin')).open('xb')as f:f.write(z)
            print(k,name,'verified',w,flush=True)
    save(out/(k+'.'+stage+'.json'),obs)
    return obs

def batch(stage,src,out,jobs=6,cpus=None):
    out.mkdir(parents=True,exist_ok=True)
    panel=read(HERE/'panel.json')
    if stage=='paired' and not (out/'forecast.json').is_file():raise ValueError('forecast first')
    stages=['V33','noPair','noSplit','neither']if stage=='controls' else [stage]
    work=[(i,v,s,src,out)for s in stages for i,v in enumerate(panel)]
    work.sort(key=lambda a:-a[1]['bytes'])
    pins=None
    if cpus:
        if len(cpus)!=jobs or len(set(cpus))!=jobs:raise ValueError('one CPU per worker')
        pins=Queue()
        for i in cpus:pins.put(i)
    with ProcessPoolExecutor(jobs,initializer=configure,initargs=(pins,)) as pool:
        pending=[pool.submit(task,j) for j in work]
        for f in as_completed(pending):f.result()
    for s in stages:
        save(out/(s+'.json'),[read(out/(v['id']+'.'+s+'.json'))for v in panel])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['forecast','paired','controls','V33','noPair','noSplit','neither'])
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,choices=range(1,9),default=6)
    p.add_argument('--cpus',type=lambda z:[int(n) for n in z.split(',')])
    a=p.parse_args()
    batch(a.stage,a.src,a.out,a.jobs,a.cpus)
