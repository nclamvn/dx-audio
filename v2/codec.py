"""DX-Audio V2. Experimental MPEG-1 Layer III recompression. LGPL-3.0-or-later."""
from pathlib import Path
import argparse,hashlib,struct,subprocess,sys
home=Path(__file__).resolve().parent
header=struct.Struct('>4sQ32s32s')
def digest(b):return hashlib.sha256(b).digest()
def core(data):
    exe=home/'dx'
    if not exe.is_file():subprocess.run(['bash',str(home/'make.sh')],check=True)
    p=subprocess.run([str(exe),'-np','-'],input=data,capture_output=True,timeout=600)
    if p.returncode or not p.stdout:raise ValueError(p.stderr.decode(errors='replace')[-480:])
    return p.stdout
def encode(data):
    payload=core(data)
    if payload[:2]!=b'DW':raise ValueError('Expected MPEG-1 Layer III input')
    return header.pack(b'DXV2',len(data),digest(data),digest(payload))+payload,'DW'
def unpack(b):
    if len(b)<header.size:raise ValueError('Incomplete header')
    magic,n,h,hp=header.unpack_from(b)
    data=b[header.size:]
    if magic!=b'DXV2' or data[:2]!=b'DW' or digest(data)!=hp:raise ValueError('Invalid or damaged stream')
    a=core(data)
    if len(a)!=n or digest(a)!=h:raise ValueError('Decoded size or digest differs')
    return a
def main():
    if sys.argv[1:]==['decode-stdin']:
        sys.stdout.buffer.write(unpack(sys.stdin.buffer.read()))
        return
    p=argparse.ArgumentParser(description='DXV2 • Only trusted input files • Experimental')
    p.add_argument('mode',choices=['pack','unpack','verify'])
    p.add_argument('src',type=Path)
    p.add_argument('dest',type=Path,help='Output file or, with verify, original MP3')
    args=p.parse_args()
    if args.mode!='verify' and args.dest.exists():p.error('Output already exists')
    x=args.src.read_bytes()
    if args.mode=='pack':
        b,_=encode(x)
        if unpack(b)!=x:raise ValueError('Round trip failed')
    else:
        b=unpack(x)
        if args.mode=='verify':
            a=args.dest.read_bytes()
            diff=abs(len(a)-len(b))+sum(i!=j for i,j in zip(a,b))
            print('Different bytes:',diff)
            if diff:raise ValueError('Mismatch')
    if args.mode!='verify':
        with args.dest.open('xb') as f:f.write(b)
    print('OK',len(b),'bytes',digest(b).hex())
if __name__=='__main__':main()
