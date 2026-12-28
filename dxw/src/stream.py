from pathlib import Path
import hashlib,subprocess,os,math,time,sys,json
A=Path(__file__).resolve().parent.parent
B=A/'build';L=A/'logs';T=A/'stats';C=A/'results'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert __debug__
def per(k,j,meta,pin):
 root=k+'-shard-'+str(j)
 p=C/(root+'.tsv');tmp=p.with_suffix('.progress');log=L/(root+'.audit')
 addr='https://huggingface.co/'+meta['model']+'/resolve/'+meta['rev']+'/'+pin['name']
 idx=B/(root+'.idx')
 base=json.load(open(f'out/{k}/{j}.json'))
 idx.write_text(''.join(' '.join(map(str,[n,*([1]+v['shape'])[-2:],v['sha'],v['packed_sha'],v['bytes'],v['modes'][0]]))+'\n' for n,v in base.items()))
 req=f"SHA256 {pin['sha']} {pin['sha']} {pin['size']}"
 if not p.is_file():
  ok=False
  for count in range(2):
   local=Path('bulk',k+'.'+str(j))
   fetch=['cat',str(local)] if local.exists()else ['curl','-fsSL','--connect-timeout','40','--max-time','1600','--speed-limit','2048','--speed-time','160',addr]
   print('START',k,j,count,time.ctime(),flush=True)
   with tmp.open('w')as dest,log.open('a')as err:
    with subprocess.Popen(fetch,stdout=subprocess.PIPE,stderr=err)as feed:
     r=subprocess.run([B/'stream',idx,pin['sha'],str(pin['size'])],stdin=feed.stdout,stdout=dest,stderr=err,env=dict(os.environ,OMP_NUM_THREADS='6',OMP_STACKSIZE='8M',OMP_DYNAMIC='false'))
     feed.stdout.close()
     code=feed.wait()
   if r.returncode==0 and code==0 and req in log.read_text():
    ok=True;tmp.replace(p);break
   print('INCOMPLETE',k,j,code,r.returncode,log.read_text()[-250:],flush=True)
  if not ok:raise RuntimeError(root)
 assert req in log.read_text()
 records=[a.split()for a in p.read_text().splitlines()]
 assert len(records)==len(base)
 for u,(name,v)in zip(records,base.items(),strict=True):
  assert name==u[0]and int(u[1])==math.prod(v['shape'])and u[4]==v['sha']and len(u[5])==64
 print('VERIFIED',k,j,len(records),time.ctime(),flush=True)
 return records
for k in (sys.argv[1:] or ['q7','q8','q14']):
 meta=json.load(open('pins/'+k+'.json'))
 rows=[]
 for j,pin in enumerate(meta['files'],1):rows+=per(k,j,meta,pin)
 n=sum(int(u[1])for u in rows);assert n==meta['params']
 sizes={mode:{'n':sum(1 for u in rows if u[2]==mode),'bytes':sum(int(u[3])for u in rows if u[2]==mode),'weights':sum(int(u[1])for u in rows if u[2]==mode)} for mode in ('vector','dx63','r54')}
 total=sum(x['bytes']for x in sizes.values())
 result=dict(model=meta['model'],revision=meta['rev'],files=meta['files'],params=n,tensors=len(rows),breakdown=sizes,payload=total,bpw=total*8/n,saving=100*(1-total/(n*2)),literal=sum(int(u[6])for u in rows),description='Verified tensor payload only. No archive metadata, alignment, runtime memory or token speed.')
 (T/(k+'-audit.json')).write_text(json.dumps(result,indent=2))
 print(k,n,total,result['bpw'],sizes,flush=True)
