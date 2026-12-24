"""DX32 research build, MPEG-1 Layer III, trusted local files only."""
import argparse,hashlib,math,os,struct,subprocess,sys,time,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
DEFAULT=6
PROFILES=(0,1,2,3,5,6,7,10,14,22,38)
header=struct.Struct('>4sBBQ32s32s')
def sha(b):return hashlib.sha256(b).digest()
def native(b,mask,score=False):
    if mask not in PROFILES:raise ValueError('Unknown profile')
    env=dict(os.environ,DX32_MODE=str(mask))
    env.pop('DX31_SCORE',None)
    if score:env['DX31_SCORE']='1'
    p=subprocess.run([str(HERE/'build/dx32'),'-np','-'],input=b,capture_output=True,env=env,timeout=1200)
    if p.returncode:raise ValueError(p.stderr.decode(errors='replace')[-480:])
    if score:
        rows=[l.split()[1:] for l in p.stderr.splitlines() if l.startswith(b'COST31 ')]
        if p.stdout or len(rows)!=1:raise ValueError('Expected model costs only')
        return rows[0]
    if not p.stdout:raise ValueError('No output')
    return p.stdout
def estimate(raw,mask=DEFAULT):
    start=time.perf_counter()
    prefix,peak,total,bits=native(raw,mask,True)
    bits=float(bits)
    overhead=int(prefix)+header.size
    slack=int(total)/(((1<<29)-int(peak))*math.log(2))
    return dict(sha256=sha(raw).hex(),mask=mask,input_bytes=len(raw),model_bits=bits,
                overhead_bytes=overhead,allowance_bits=slack,
                predicted_bytes=round(overhead+(bits+.2*slack)/8),
                ceiling_bytes=math.ceil(overhead+(bits+slack+10)/8),
                elapsed_s=round(time.perf_counter()-start,5))
def encode(raw,mask=DEFAULT):
    if not raw or raw.startswith((b'DZ',b'DX32')):raise ValueError('MP3 input required')
    stream=native(raw,mask)
    if stream[:2]!=b'DZ':raise ValueError('Expected MPEG-1 Layer III')
    return header.pack(b'DX32',1,mask,len(raw),sha(raw),sha(bytes([1,mask])+stream))+stream
def decode(blob):
    if len(blob)<header.size:raise ValueError('Short archive')
    magic,version,mask,n,h,hp=header.unpack_from(blob)
    s=blob[header.size:]
    if magic!=b'DX32' or version!=1 or mask not in PROFILES or s[:2]!=b'DZ' or sha(bytes([1,mask])+s)!=hp:raise ValueError('Damaged archive')
    raw=native(s,mask)
    if len(raw)!=n or sha(raw)!=h:raise ValueError('Recovery failed')
    return raw
if __name__=='__main__':
    if sys.argv[1:]==['decode-stdin']:
        sys.stdout.buffer.write(decode(sys.stdin.buffer.read()))
        sys.exit(0)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['estimate','pack','unpack','verify'])
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path,nargs='?')
    p.add_argument('--profile',type=int,choices=PROFILES,default=DEFAULT)
    p.add_argument('--bytes',type=int)
    a=p.parse_args()
    if a.action!='estimate' and a.dest is None:p.error('Destination or original required')
    if a.action in ('pack','unpack') and a.dest.exists():p.error('Destination exists')
    if not (HERE/'build/dx32').is_file():subprocess.run([sys.executable,str(HERE/'build.py')],check=True)
    b=a.source.read_bytes()
    mask=a.profile
    if a.action=='estimate':
        r=estimate(b,mask)
        r['reduction_pct']=round(100*(1-r['predicted_bytes']/len(b)),6)
        if a.bytes is not None:r['budget']='within_ceiling' if r['ceiling_bytes']<=a.bytes else 'not_confirmed'
        print(json.dumps(r,indent=2));sys.exit(0)
    if a.action=='pack':
        out=encode(b,mask)
        if decode(out)!=b:raise ValueError('Round trip failed')
    else:out=decode(b)
    if a.action=='verify':
        if out!=a.dest.read_bytes():raise ValueError('Mismatch')
        print('Different bytes: 0')
    else:
        with a.dest.open('xb') as f:f.write(out)
    print('OK',len(out),sha(out).hex())
