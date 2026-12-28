from bench import *
plan=json.loads((A/'src/protocol.json').read_text())
def once(base,arm,q,n,cold=False,policy='auto'):
 p=A/'results'/(base+arm+'.json')
 if p.is_file():
  z=json.loads(p.read_text())
  assert (z['steps'],z['threads'],z['prompt'],z['exe'],z['cold'],z['policy'])==(n,8,queries[q],sha(A/'build'/arm),cold,policy)
  return z
 return one(base,arm,q,n,8,cold=cold,policy=policy)
def pair(base,order,q,n,cold=False):
 v=[once(base,a,q,n,cold) for a in order]
 for u in v[1:]:same(u,v[0])
 print('MATCH',base,n+1,order,[round(sum(x['s']for x in z['seq'][1:]),4)for z in v],flush=True)
for mode in sys.argv[1:]:
 if mode=='long':pair('long','SD',1,2048)
 elif mode in ('short','extended'):
  n=16 if mode=='short' else 2048
  for i,order in enumerate(['SD','DS','DS','SD','DS','SD']*5):
   pair(mode+('%02d'%i),order,i%3,n)
 elif mode=='cold':
  for i,order in enumerate(plan['cold']['order']):pair('cold'+str(i),order,0,1,True)
 elif mode=='controls':
  for i,order in enumerate(['SAFD','DFAS','FDAS','ASDF']):
   pair('control'+str(i),order,i%3,32)
 elif mode=='reverse':pair('reverse','DS',2,2048)
 else:raise ValueError(mode)
