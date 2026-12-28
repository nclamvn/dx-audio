import urllib.parse,hashlib,json,subprocess,sys,concurrent.futures as cf
from pathlib import Path
A=Path(__file__).resolve().parent.parent
B=A/'build';L=A/'stats'
repos={'gemma':'google/gemma-4-E2B-it/4adf15748de9e1a0097b6274cee9c15836c41c37','llama':'TinyLlama/TinyLlama-1.1B-Chat-v1.0/fe8a4ea1ffedaf415f4da2f062534de366a451e6','smol':'HuggingFaceTB/SmolLM2-360M-Instruct/a10cc1512eabd3dde888204e902eca88bddb4951'}
def pull(k,start,n):
 repo,rev=repos[k].rsplit('/',1)
 uri='https://huggingface.co/'+repo+'/resolve/'+rev+'/model.safetensors'
 z=subprocess.run(['curl','-fsSL','--retry','1','--max-time','90','--max-filesize',str(n),'--range',f'{start}-{start+n-1}',uri],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if z.returncode or len(z.stdout)!=n:raise RuntimeError((k,z.stderr[:160],len(z.stdout)))
 return z.stdout
def metadata(k):
 b=pull(k,0,262144);n=int.from_bytes(b[:8],'little')
 if n>len(b)-8:b=pull(k,0,n+8)
 q=json.loads(b[8:8+n])
 d={x:v for x,v in q.items()if 'layers.' in x and ('mlp.' in x or 'self_attn.' in x)and len(v['shape'])==2 and ('vision' not in x and 'audio'not in x)}
 layers=sorted(set(int(x.split('layers.')[1].split('.')[0])for x in d))
 mid=layers[len(layers)//2];d={x:v for x,v in d.items()if f'layers.{mid}.' in x}
 print(k,mid,[(x,v['shape'],v['dtype'])for x,v in d.items()],flush=True)
 (L/(k+'.meta.json')).write_text(json.dumps(dict(reference=repos[k],data=d,offset=n+8,layer=mid),indent=1))
def fetch(k):
 d=json.loads((L/(k+'.meta.json')).read_text())
 a0=min(v['data_offsets'][0] for v in d['data'].values());b0=max(v['data_offsets'][1] for v in d['data'].values())
 buf=pull(k,d['offset']+a0,b0-a0)
 for name,v in d['data'].items():
  a,b=v['data_offsets'];r,c=v['shape']
  if v['dtype']!='BF16' or c%256:continue
  p=B/(k+'-'+name);val=buf[a-a0:b-a0];p.write_bytes(val)
  v['sha256']=hashlib.sha256(val).hexdigest();print(name,b-a,v['sha256'],flush=True)
 (L/(k+'.sample.json')).write_text(json.dumps(d,indent=1))
if __name__=='__main__':
 if sys.argv[1]=='meta':
  with cf.ThreadPoolExecutor(3)as pool:
   def run(k):
    try:metadata(k)
    except Exception as e:print(k,str(e))
   list(pool.map(run,repos))
 else:fetch(sys.argv[1])
