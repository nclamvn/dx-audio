"""Research tool. Local, trusted MPEG-1 Layer III files only."""
from experiment import *
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('op',choices=['pack','unpack','verify'])
    p.add_argument('src',type=Path);p.add_argument('dest',type=Path)
    a=p.parse_args()
    if a.op!='verify' and a.dest.exists():p.error('Destination already exists')
    if not (HERE/'build/lab').is_file():subprocess.run([sys.executable,str(HERE/'build.py')],check=True)
    b=a.src.read_bytes()
    if a.op=='pack':
        if not b or b[:2] in [b'DX',b'DZ']:p.error('MP3 input required')
        z,_=raw(b,7,3)
        out=wrap(b,z,'candidate',3)
        if unpack(out)!=b:raise ValueError('Round trip differs')
    else:out=unpack(b)
    if a.op=='verify':
        if a.dest.read_bytes()!=out:raise ValueError('Mismatch')
        print('Different bytes: 0')
    else:
        with a.dest.open('xb') as f:f.write(out)
    print(len(out),sha(out).hex())
