"""Collect non-core diagnostic events from frozen V3.3 archives only."""
import sys,os,csv,json,hashlib,subprocess,argparse,math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'gate33'))
import codec33 as v
def check(ok,label):
    if not ok:raise ValueError(label)
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,z):
    with p.open('x')as f:json.dump(z,f,indent=2);f.write('\n')
names=('core id3_head id3_tail padding_run switching_run block_type global_gain slength stereo_ms '
       'big_pairs region0 region1 huff0 huff1 huff2 count1_table sharing preemphasis coarse_sf '
       'subblock_gain sf_long sf_short sv_bound bound_fix ext_length ext_tail ancillary_bit '
       'stuff_length stuff_bit bitrate aux_size predict_aux ext_cross').split()
def sources():
    rows=read(H.parent/'gate35/observed.json')
    check(len(rows)==18 and len({o['input']for o in rows})==18,'panel')
    return rows
def validate(o,z):
    k=o['id']
    check(z['id']==k and z['input']==o['input']==z['restored']and z['archive']==o['archive'],k)
    check(z['cmp']==0 and z['different_bytes']==0,k)
    a=z['fields']
    check(list(a)==names,k)
    check(a['core']['steps']==a['core']['symbols']==o['events']and abs(a['core']['bits']-o['bits'])<.01,k)
    check(z['steps']==sum(x['steps']for x in a.values())==o['all_events'],k)
    check(z['peak']==o['peak']and z['scales']==o['scale_sum'],k)
    check(abs(z['bits']-o['all_bits'])<.01 and abs(sum(x['bits']for x in a.values())-z['bits'])<.01,k)
    check(all(x['steps']>=x['symbols']>=0 and x['bits']>=0 for x in a.values()),k)
def job(args):
    root,out,o=args;k=o['id']
    target=out/(k+'.json')
    trace=out/(k+'.trace')
    raw=root/('transfer'if k.startswith('new-')else 'primary')/(k+'.mp3')
    b=raw.read_bytes()
    a=(root/'archives'/(k+'.dx33')).read_bytes()
    check(len(a)==o['v33'] and sha(a)==o['archive']and sha(b)==o['input']and len(b)==o['mp3'],k)
    if target.exists():
        z=read(target);validate(o,z);check(z['trace']==digest(trace),k);return z
    magic,version,profile,n,h,d=v.header.unpack_from(a)
    payload=a[v.header.size:]
    check((magic,version,profile,n,h.hex())==(b'DX33',1,44,len(b),sha(b))and sha(a[4:6]+payload)==d.hex(),k)
    tmp=out/(k+'.tmp')
    env=dict(os.environ,DX32_MODE='6',DX33_MODE='44',DX36_OUT=str(tmp.resolve()))
    env.pop('DX31_SCORE',None)
    p=subprocess.run([H/'build/observe','-np','-'],input=payload,capture_output=True,env=env,timeout=1800)
    check(p.returncode==0,(k,p.returncode,p.stderr[-480:]))
    check(p.stdout==b and sha(p.stdout)==o['restored'],k)
    subprocess.run(['cmp',raw,'-'],input=p.stdout,check=True)
    rows=[s.split()for s in p.stderr.splitlines()if s.startswith(b'ROW36 ')]
    _,steps,bits,peak,scales=next(s.split()for s in p.stderr.splitlines()if s.startswith(b'ALL36 '))
    fields={names[int(i)]:dict(symbols=int(n),steps=int(t),bits=float(b))for _,i,n,t,b in rows}
    z=dict(id=k,input=sha(b),archive=sha(a),restored=sha(p.stdout),cmp=0,different_bytes=0,
           trace=digest(tmp),steps=int(steps),bits=float(bits),peak=int(peak),scales=int(scales),fields=fields)
    validate(o,z)
    check(tmp.stat().st_size==32*sum(fields[n]['symbols']for n in names[1:]),k)
    tmp.rename(trace)
    write(target,z)
    print(k,'OK',round(z['bits']-fields['core']['bits'],3),flush=True)
    return z
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('data',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    args=cli.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(args.jobs)as pool:
        result=list(pool.map(job,[(args.data,args.out,o)for o in sources()]))
    write(args.out/'observed.json',result)
