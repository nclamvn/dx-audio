"""Seven middle-layer matvecs per model. Never extrapolate their timings to tokens per second."""
import json,hashlib,math,os,subprocess
from pathlib import Path
A=Path(__file__).resolve().parent.parent
def indices(k):
 if k.startswith('q'):
  cfg=json.load(open('pins/'+k+'.json'));layer=cfg['cfg']['num_hidden_layers']//2
  for j in range(1,len(cfg['files'])+1):
   p=Path('recheck',f'{k}.{j}.middle')
   if not p.exists():continue
   off=0
   for name,v in json.load(open(f'out/{k}/{j}.json')).items():
    if not name.startswith(f'model.layers.{layer}.'):continue
    if len(v['shape'])==2:yield str(p),off,name,*v['shape'],v['sha']
    off+=2*math.prod(v['shape'])
   assert off==p.stat().st_size
 else:
  d=json.load(open(A/'stats'/(k+'.sample.json')))
  for name,v in d['data'].items():
   assert v['dtype']=='BF16'
   yield str(A/'build'/(k+'-'+name)),0,name,*v['shape'],v['sha256']
if __name__=='__main__':
 for k in ('q7','q8','q14','llama','gemma'):
  records=list(indices(k));assert len(records)==7
  with (A/'logs'/(k+'.layer')).open('w')as err,(A/'results'/(k+'.csv')).open('w')as f:
   s=''.join(' '.join(map(str,x))+'\n' for x in records)
   p=subprocess.run(['taskset','-c','1-8',A/'build/layers'],text=True,input=s,env=dict(os.environ,OMP_STACKSIZE='8M',OMP_NUM_THREADS='8',OMP_PLACES='{1}:8:1',OMP_PROC_BIND='true',OMP_DYNAMIC='false',GOMP_SPINCOUNT='10000'),stdout=f,stderr=err)
   assert p.returncode==0,(k,p.returncode)
  print(k,'verified',flush=True)
