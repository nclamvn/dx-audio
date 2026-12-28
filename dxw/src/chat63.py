"""Direct, single-sequence Qwen2.5-3B-Instruct. Each JSONL question starts a new KV cache."""
import argparse,os,sys,json,subprocess,time
from tokenizers import Tokenizer
from envelope import A,B,data,load
def chat(p,tokenizer,prompt,limit):
 if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>8192:raise ValueError('Invalid question')
 seq=tokenizer.encode('<|im_start|>user\n'+prompt+'<|im_end|>\n<|im_start|>assistant\n',add_special_tokens=False).ids
 if not 1<=len(seq)<=512 or not isinstance(limit,int) or not 1<=limit<=4096-len(seq):raise ValueError('Limit exceeded')
 tic=time.monotonic();out=[];tokens=[];size=len(seq)
 for i in range(limit):
  p.stdin.write(' '.join(map(str,[len(seq)]+seq))+'\n');p.stdin.flush();seq=[]
  obj=json.loads(p.stdout.readline());out.append(obj)
  if obj['id'] in (151643,151645):break
  tokens.append(obj['id'])
 return dict(answer=tokenizer.decode(tokens),ids=[x['id']for x in out],logits_sha256=[x['sha']for x in out],input_tokens=size,elapsed_s=time.monotonic()-tic,finish='eos' if len(out)>len(tokens)else 'limit')
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 grp=ap.add_mutually_exclusive_group(required=True)
 grp.add_argument('question',nargs='?');grp.add_argument('--jsonl',action='store_true')
 ap.add_argument('--tokens',type=int,default=256)
 ap.add_argument('--threads',type=int,default=min(8,len(os.sched_getaffinity(0))))
 args=ap.parse_args()
 assert 1<=args.threads<=9
 load();tok=Tokenizer.from_file(str(B/'tokenizer.json'))
 env=dict(os.environ,OMP_NUM_THREADS=str(args.threads),OMP_STACKSIZE='8M',OMP_DYNAMIC='false',OMP_PROC_BIND='true',GOMP_SPINCOUNT='10000',TOKENIZERS_PARALLELISM='false')
 with open(B/'chat.log','w')as err:
  p=subprocess.Popen([B/'D',B/'q30.desc',B/'model.idx',data,'4096'],text=True,env=env,stdout=subprocess.PIPE,stdin=subprocess.PIPE,stderr=err)
  try:
   ready=json.loads(p.stdout.readline());assert ready['vocab']==151936
   if args.jsonl:
    for line in sys.stdin:
     try:
      q=json.loads(line);x=chat(p,tok,q['prompt'],q.get('tokens',args.tokens))
     except (TypeError,ValueError,KeyError)as e:x={'error':str(e)}
     print(json.dumps(x,ensure_ascii=False),flush=True)
   else:print(chat(p,tok,args.question,args.tokens)['answer'])
   p.stdin.write('-1\n');p.stdin.flush();assert p.wait(timeout=45)==0
  finally:
   if p.poll()==None:p.kill();p.wait()
