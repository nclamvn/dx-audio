"""Single process per arm. Run only from the prepared engine directory."""
from pathlib import Path
import time,json,sys,os,subprocess,hashlib
A=Path(__file__).resolve().parent.parent
clock=time.monotonic
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert __debug__
queries=json.loads((A/'src/prompts.json').read_text())['ids']
def cache(p,cold):
 with p.open('rb')as h:
  if cold:
   os.fsync(h.fileno());os.posix_fadvise(h.fileno(),0,0,os.POSIX_FADV_DONTNEED)
  else:
   while h.read(4<<20):pass
def one(label,arm,qn,steps,nt,cap=4096,cold=False,policy='auto',warm=True):
 name=label+arm
 path=A/'results'/(name+'.json')
 assert not path.exists(),path
 assert 0<nt<=9
 physical=arm in ('S','F')
 gg=Path('bulk/stock.gguf' if physical else 'build/q30.desc')
 idx=A/'build/model.idx' if arm=='D' else Path('build/q30.idx')
 data=A/'build/weights.dx63' if arm=='D' else Path('bulk/q30.dx62')
 model=gg if physical else data
 q=queries[qn] if type(qn)==int else qn
 assert len(q)+steps<=cap
 base=9-nt
 env=dict(os.environ,OMP_PLACES='{'+str(base)+'}:'+str(nt)+':1',OMP_NUM_THREADS=str(nt),OMP_STACKSIZE='8M',OMP_DYNAMIC='false',OMP_PROC_BIND='true',GOMP_SPINCOUNT='10000',MALLOC_ARENA_MAX='1',MALLOC_MMAP_THRESHOLD_='524288',DX63_PLAN=policy)
 for k in ['OMP_WAIT_POLICY','GLIBC_TUNABLES','DX58_POLICY']:env.pop(k,None)
 exe=A/'build'/arm
 meta=dict(name=name,arm=arm,threads=nt,context=cap,history=len(q),prompt=q,steps=steps,cold=cold,policy=policy,exe=sha(exe),modelbytes=model.stat().st_size)
 cache(model,cold)
 cmd=['taskset','-c',f'{base}-8',str(exe),str(gg),str(idx),str(data),str(cap)]
 with (A/'logs'/(name+'.log')).open('w')as err,(A/'logs'/(name+'.jsonl')).open('w') as raw:
  start=clock()
  p=subprocess.Popen(cmd,text=True,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err)
  def get(seq=None):
   if seq is not None:
    p.stdin.write(' '.join(map(str,[len(seq)]+list(seq)))+'\n');p.stdin.flush()
   line=p.stdout.readline()
   if not line:raise RuntimeError((name,p.poll(),(A/'logs'/(name+'.log')).read_text()[-350:]))
   return json.loads(line)
  try:
   info=get();meta.update(ready=info,startup_s=clock()-start)
   if not cold and warm:
    get([12,123,233,21,532,213]);get([])
   t0=clock();seq=[get(q)];meta.update(first_s=clock()-start,prefill_wall=clock()-t0)
   print(name,'ready',round(meta['startup_s'],3),'first',round(meta['first_s'],3),info['rss'],flush=True)
   print(json.dumps(meta),file=raw,flush=True);print(json.dumps(seq[0]),file=raw,flush=True)
   t0=clock()
   for i in range(1,steps+1):
    x=get([]);seq.append(x);print(json.dumps(x),file=raw,flush=True)
    assert x['dx']==(0 if arm=='S' else 253)
    if i%256==0 or i==steps:print(name,i,round(i/sum(v['s'] for v in seq[1:]),3),'t/s',x['hwm'],'KiB',flush=True)
   meta.update(decode_wall=clock()-t0,seq=seq)
   p.stdin.write('-1\n');p.stdin.flush();assert p.wait(timeout=45)==0
  finally:
   if p.poll()==None:p.kill();p.wait()
  assert info['vocab']==151936 and all(0<=x['id']<151936 and len(x['sha'])==64 for x in seq)
  path.write_text(json.dumps(meta,ensure_ascii=False))
  return meta
def same(x,y):
 assert x['prompt']==y['prompt'] and x['threads']==y['threads'] and x['context']==y['context']
 for i,(u,v) in enumerate(zip(x['seq'],y['seq'],strict=True)):
  assert (u['sha'],u['id'])==(v['sha'],v['id']),(x['name'],y['name'],i)
if __name__=='__main__':
 lab,arm,q,n,nt=sys.argv[1:6];one(lab,arm,int(q),int(n),int(nt))
