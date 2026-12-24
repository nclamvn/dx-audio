"""Recreate the development screen. Never use holdout outcomes as input."""
from trial import *
DEV=sorted(read(HERE.parent/'gate31/holdout.json'),key=lambda x:x['bytes'])[:5]
PROFILES=(0,1,2,3,6,22)
def check_dev(args):
    track,m,src,cache=args
    k=track['id']
    f=src/(k+'.mp3')
    raw=f.read_bytes()
    if sha(raw)!=track['sha256']:raise ValueError(k)
    if cache is None:
        a=new.encode(raw,m)
    else:
        stream=(cache/(k+'.'+str(m))).read_bytes()
        a=new.header.pack(b'DX32',1,m,len(raw),new.sha(raw),new.sha(bytes([1,m])+stream))+stream
    recovered=new.decode(a)
    if recovered!=raw:raise ValueError('recovery')
    subprocess.run(['cmp',str(f),'-'],input=recovered,check=True)
    return dict(id=k,profile=m,bytes=len(a),archive=sha(a),restored=sha(recovered),diff=0)
def work(src,cache=None):
    return [(r,m,src,cache) for r in reversed(DEV) for m in PROFILES]
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('src',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,choices=range(1,9),default=8)
    a=cli.parse_args()
    with ProcessPoolExecutor(a.jobs) as pool:save(a.out,list(pool.map(check_dev,work(a.src))))
