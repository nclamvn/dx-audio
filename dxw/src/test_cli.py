import subprocess,json,sys
from envelope import A
q=json.loads((A/'src/prompts.json').read_text())
ids=[1,0,1];msg=''.join(json.dumps({'prompt':q['questions'][j],'tokens':12})+'\n' for j in ids)
ret=subprocess.check_output([sys.executable,A/'src/chat63.py','--jsonl'],input=msg,text=True)
for x,i in zip(ret.splitlines(),ids,strict=True):
 z=json.loads(x);base='short00S'if i==0 else 'longS';ref=json.loads((A/'results'/(base+'.json')).read_text())['seq'][:12]
 assert z['ids']==[y['id']for y in ref]and z['logits_sha256']==[y['sha'] for y in ref]
(A/'stats/cli.jsonl').write_text(ret)
print('36 results in three independent questions matched the stock baseline.')
