import subprocess,sys,hashlib,json,math,os
from envelope import load,dec,A,B,data
from array import array
m=load()
t=json.load(open('lab/prev/base/dx54/inputs/q30.json'))['weights']
p=dec(m['desc']);off=len(p)-4*241664
vec={}
for k,(shape,dig)in t.items():
 if len(shape)==1:
  n=4*shape[0];v=array('I',p[off:off+n]);off+=n
  assert all(x&65535==0 for x in v)
  v=array('H',(x>>16 for x in v)).tobytes();assert hashlib.sha256(v).hexdigest()==dig
  vec[k]=v
assert off==len(p) and len(vec)==181
matkeys=iter(row.split()[1]for row in m['idx'].splitlines())
parts=[v for v in m['pin']['files']if 'sha256'in v]
results=[]
with open(A/'logs/proof.log','w')as err,subprocess.Popen([B/'verify',B/'model.idx',data],stdout=subprocess.PIPE,stderr=err,env=dict(os.environ,OMP_NUM_THREADS='8',OMP_STACKSIZE='8M'))as proc:
 for pin,part in zip(parts,m['parts'],strict=True):
  h=hashlib.sha256();header=dec(part['header']);h.update(header);n=len(header)
  out=open(sys.argv[1]+'/'+pin['name'],'xb')if len(sys.argv)>1 else None
  if out:out.write(header)
  for k in part['names']:
   sz=math.prod(t[k][0])*2
   if k in vec:h.update(vec[k]);out and out.write(vec[k])
   else:
    assert k==next(matkeys)
    left=sz
    while left:
     b=proc.stdout.read(min(left,1<<20));assert b;h.update(b);left-=len(b);out and out.write(b)
   n+=sz
  if out:out.close()
  assert pin['size']==n and h.hexdigest()==pin['sha256']
  results.append(dict(name=pin['name'],sha256=h.hexdigest(),bytes=n,tensors=len(part['names'])))
 assert not proc.stdout.read(1) and proc.wait()==0
assert next(matkeys,None)==None
blocks=sum(int(l.split()[2])for l in (A/'logs/proof.log').read_text().splitlines())
r=dict(parts=results,tensors=len(t),vectors=len(vec),matrices=len(t)-len(vec),blocks=blocks,word_plans=4)
print(r);(A/'stats/proof.json').write_text(json.dumps(r,indent=1))
