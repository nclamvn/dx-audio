"""Reproduce archive ledgers, residual tests and paired interventions, from local files."""
import os,hashlib,json,struct,subprocess,sys,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
REF=HERE.parent/'gate31'
FOCUS=['magic-space','dungeon-theme-0','insurgent','prepare-your-swords']
KEYS=['tags','side','scales','bounds','magnitudes','small','signs','extensions','aux','end']
WIN='i blocks short ms signs hit2 voted2 active peaks mag err16 longhit2 longsign lines magnitudes small signbits extensions'.split()
FAM={'P':1,'R':2,'E':3}
dx31=struct.Struct('>4sBQ32s32s')
dx3b=struct.Struct('>4sBbQ32s32s')
def read(f):return json.loads(f.read_bytes())
def sha(b):return hashlib.sha256(b).digest()
def raw(b,mask,variant=0,cut=False,obs=False,shadow=False):
    env=dict(os.environ,DX31_MASK=str(mask),PROFILE=str(variant),CUT=str(int(cut)),OBSERVE=str(int(obs)),SHADOW=str(int(shadow)))
    env.pop('DX31_SCORE',None)
    p=subprocess.run([str(HERE/('build/lab' if mask else 'build/original')),'-np','-'],env=env,input=b,capture_output=True,timeout=1200)
    if p.returncode or not p.stdout:raise ValueError((p.returncode,p.stderr[-300:]))
    return p.stdout,p.stderr.decode(errors='replace')
def wrap(b,z,method,variant):
    if z[:2]!=b'DZ':raise ValueError('Unexpected input')
    if method=='V2':
        z=b'DW'+z[2:]
        return struct.pack('>4sQ32s32s',b'DXV2',len(b),sha(b),sha(z))+z
    if method=='CTD':return dx31.pack(b'DX31',7,len(b),sha(b),sha(b'\x07'+z))+z
    flags=struct.pack('>Bb',7,variant)
    return dx3b.pack(b'DX3B',7,variant,len(b),sha(b),sha(flags+z))+z
def unpack(blob):
    if blob[:4]==b'DX31':
        magic,m,n,h,hp=dx31.unpack_from(blob);v=0;prefix=bytes([m]);payload=blob[dx31.size:]
    elif blob[:4]==b'DX3B':
        magic,m,v,n,h,hp=dx3b.unpack_from(blob);prefix=struct.pack('>Bb',m,v);payload=blob[dx3b.size:]
        if v not in (1,-1,2,-2,3,-3,9):raise ValueError('Profile')
    else:raise ValueError('Format')
    if m!=7 or payload[:2]!=b'DZ' or sha(prefix+payload)!=hp:raise ValueError('Integrity')
    d,_=raw(payload,m,0 if v==9 else v,v==9)
    if len(d)!=n or sha(d)!=h:raise ValueError('Invalid recovery')
    return d
def meters(text,size):
    l={};short={};w=[];p={}
    for row in text.splitlines():
        a=row.split()
        if not a:continue
        if a[0]=='LEDGER':
            i,t,u,v=map(int,a[1:])
            if u+v!=t:raise ValueError('Block total')
            l[KEYS[i]]=t
            if i in range(4,8):short[KEYS[i]]=v
        if a[0]=='WIN':
            if len(a)-1!=len(WIN):raise ValueError(a)
            w.append(dict(zip(WIN,map(int,a[1:]))))
        if a[0]=='PROBE':
            p['PRE'[int(a[1])-1]]=dict(events=int(a[2]),plain_bits=float(a[3]),feature_bits=float(a[4]))
    if len(l)!=10 or len(p)!=3 or not w:raise ValueError('Missing ledger')
    if sum(sum(r[x] for x in ['magnitudes','small','signbits','extensions']) for r in w)!=sum(l[k] for k in short):raise ValueError('Window mismatch')
    l['header']=8*size-sum(l.values())
    return dict(bits=l,short=short,probes=p,windows=w)
def run(t,method,src,fam):
    k=t['id'];path=src/(k+'.mp3');b=path.read_bytes()
    if sha(b).hex()!=t['sha256'] or len(b)!=t['bytes']:raise ValueError(k)
    profile={'CTD':0,'V2':0,'cut':9,'control':-fam,'candidate':fam}[method]
    observe=method in ('V2','CTD') and k in OLD
    s,log=raw(b,0 if method=='V2' else 7,profile if profile!=9 else 0,profile==9,observe,observe and method=='CTD')
    a=wrap(b,s,method,profile)
    r=dict(id=k,method=method,source=t['sha256'],profile=profile,size=len(a),archive=sha(a).hex())
    if observe:
        ref=next(v for v in read(REF/(method+'.json')) if v['id']==k)
        if ref['archive_sha256']!=r['archive'] or ref['stored_bytes']!=len(a):raise ValueError('Reference mismatch '+k)
        r.update(meters(log,len(a)))
        if r['bits']['header']//8 not in [(87 if method=='V2' else 88)+n for n in [0,11,19,37,55,73]]:
            raise ValueError((k,r['bits']['header']))
    else:
        d=unpack(a)
        if d!=b:raise ValueError('Round trip')
        subprocess.run(['cmp',str(path),'-'],input=d,check=True)
        r['restored']=sha(d).hex();r['diff']=0
    print(k,method,len(a),flush=True)
    return r
OLD={t['id']:t for t in read(REF/'holdout.json')}
def execute(task):
    k,m=task
    dest=args.out/(k+'.'+m+'.json')
    if dest.exists():raise FileExistsError(dest)
    r=run(tracks[k],m,args.src,fam)
    with dest.open('x') as f:json.dump(r,f,separators=(',',':'));f.write('\n')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('stage',choices=['ledger','mask','check','remainder','new'])
    cli.add_argument('src',type=Path);cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,default=6)
    cli.add_argument('--panel',choices=['A','B'],default='A')
    args=cli.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    tracks={r['id']:r for r in read(HERE/('panel'+args.panel+'.json'))} if args.stage=='new' else OLD
    fam=FAM[read(args.out/'choice.json')['choice']] if args.stage in ('check','new','remainder') else 0
    methods={'ledger':['CTD','V2'],'mask':['cut'],'check':['candidate'],'remainder':['candidate'],'new':['CTD','control','candidate']}[args.stage]
    keys=FOCUS if args.stage in ('mask','check') else list(tracks)
    if args.stage=='remainder':keys=[k for k in keys if k not in FOCUS]
    tasks=[(k,m) for m in methods for k in sorted(keys,key=lambda k:-tracks[k]['bytes'])]
    with ThreadPoolExecutor(args.jobs) as pool:list(pool.map(execute,tasks))
