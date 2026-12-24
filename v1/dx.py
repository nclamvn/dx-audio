"""DXV1. Use on trusted local files. LGPL-3.0-or-later. 24 December 2026."""
from pathlib import Path
import argparse,hashlib,struct,subprocess,sys,time
HERE=Path(__file__).resolve().parent
HEADER=struct.Struct('>4sQ32s32s')
def digest(b):return hashlib.sha256(b).digest()
def run(data):
    exe=HERE/'dx'
    if not exe.is_file():subprocess.run(['bash',str(HERE/'make.sh')],check=True)
    t=time.perf_counter()
    p=subprocess.run([str(exe),'-np','-'],input=data,capture_output=True,timeout=600)
    if p.returncode or not p.stdout:raise ValueError(p.stderr.decode(errors='replace'))
    print(f'{len(data)} -> {len(p.stdout)} bytes in {time.perf_counter()-t:.2f} s',file=sys.stderr)
    return p.stdout
def wrap(src,stream):
    if stream[:2]!=b'DV':raise ValueError('Invalid inner stream')
    return HEADER.pack(b'DXV1',len(src),digest(src),digest(stream))+stream
def unpack(data):
    if len(data)<HEADER.size:raise ValueError('Incomplete header')
    magic,length,sha,inner=HEADER.unpack_from(data)
    stream=data[HEADER.size:]
    if magic!=b'DXV1' or stream[:2]!=b'DV' or digest(stream)!=inner:raise ValueError('Invalid or damaged file')
    src=run(stream)
    if len(src)!=length or digest(src)!=sha:raise ValueError('Wrong length or SHA-256')
    return src
def main():
    p=argparse.ArgumentParser(description='DXV1 local compression experiment')
    p.add_argument('mode',choices=['pack','unpack','verify'])
    p.add_argument('src',type=Path)
    p.add_argument('dest',type=Path,help='Output for pack/unpack, original MP3 for verify')
    a=p.parse_args()
    if a.mode!='verify' and a.dest.exists():p.error('Destination already exists')
    data=a.src.read_bytes()
    if a.mode=='pack':
        out=wrap(data,run(data))
        if unpack(out)!=data:raise ValueError('Round trip failed')
    else:
        out=unpack(data)
        if a.mode=='verify':
            src=a.dest.read_bytes()
            n=abs(len(src)-len(out))+sum(a!=b for a,b in zip(src,out))
            print(f'Different bytes: {n}')
            if n:raise ValueError('Mismatch')
    if a.mode!='verify':
        with a.dest.open('xb') as f:f.write(out)
    print(f'OK  {len(out)} bytes  SHA-256 {digest(out).hex()}')
if __name__=='__main__':main()
