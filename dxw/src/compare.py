from pathlib import Path
import os,sys,json,statistics,csv
A=Path(__file__).resolve().parent.parent
for lab in sys.argv[1:]:
 ps=sorted((A/'results').glob(lab+'*S.json'))
 done=0;s=d=0.;wins=0;matched=0
 for p in ps:
  path=p.with_name(p.name.replace('S.json','D.json'))
  if not path.exists():continue
  v=json.loads(p.read_text())['seq'];u=json.loads(path.read_text())['seq']
  assert [(x['sha'],x['id']) for x in v]==[(x['sha'],x['id']) for x in u]
  done+=1;matched+=len(v)
  a,b=[sum(x['s']for x in tr[1:])for tr in (v,u)]
  s+=a;d+=b;wins+=a>b
 if done:
  print(lab,done,matched,wins,round((matched-done)/s,4),round((matched-done)/d,4),round((s/d-1)*100,3))
