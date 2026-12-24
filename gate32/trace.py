"""Post-lock diagnosis. Decode optimized DX32 streams using a generic x86-64 build."""
from trial import *
import shutil
TRACE=r'''
struct Accuracy32 {
    long long n=0,signs=0,total=0,err=0,fixed=0,err_nz=0,fixed_nz=0,hits=0,fixed_hits=0;
    static int score(int z,int y){return !z?1:2*((z<0)==(y<0));}
    void account(int y,int orig,int mu){
        ++n;
        int d=abs(y*16-orig),f=abs(y*16-mu);
        err+=d;fixed+=f;
        if(!y)return;
        ++signs;total+=abs(y)*16;err_nz+=d;fixed_nz+=f;
        hits+=score(orig,y);fixed_hits+=score(mu,y);
    }
    ~Accuracy32(){
        fprintf(stderr,"\nMETRICS32 %lld %lld %lld %lld %lld %lld %lld %lld %lld\n",
                n,signs,total,err,fixed,err_nz,fixed_nz,hits,fixed_hits);
    }
};
static Accuracy32 accuracy;
'''
b=HERE/'build'/'generic'
def build():
    b.mkdir(exist_ok=True)
    for n in ['dx.cpp','aricoder.cpp','mixer.hpp','tables.hpp','features.hpp','cost.hpp','diagnostic.hpp']:
        shutil.copyfile(HERE/'build'/n,b/n)
    h=(HERE/'residual.hpp').read_text()
    marker='void learn(int y,int orig){'
    if h.count(marker)!=1:raise ValueError('hook')
    (b/'residual.hpp').write_text(TRACE+h.replace(marker,marker+'accuracy.account(y,orig,mu);'))
    subprocess.run([os.getenv('CXX','c++'),'-O3','-std=gnu++17','-ffp-contract=off','-DUNIX','-w','-I../upstream',
                    'dx.cpp','aricoder.cpp','../upstream/bitops.cpp','../upstream/huffmp3.cpp','-o','trace'],cwd=b,check=True)
def trace(args):
    t,source,out,ref=args
    k=t['id']
    blob=(out/(k+'.V32.bin')).read_bytes()
    magic,version,mask,size,h,hp=new.header.unpack_from(blob)
    stream=blob[new.header.size:]
    if ((magic,version,mask,size,h.hex())!=(b'DX32',1,6,t['bytes'],t['sha256']) or
        new.sha(bytes([version,mask])+stream)!=hp or sha(blob)!=ref['V32']['archive']):
        raise ValueError('archive '+k)
    env=dict(os.environ,DX32_MODE='6');env.pop('DX31_SCORE',None)
    r=subprocess.run([str(b/'trace'),'-np','-'],input=stream,env=env,capture_output=True,check=True,timeout=1200)
    if new.sha(r.stdout)!=h or r.stdout!=source.read_bytes():raise ValueError('decoded '+k)
    subprocess.run(['cmp',str(source),'-'],input=r.stdout,check=True)
    log=[a.split()[1:] for a in r.stderr.splitlines() if a.startswith(b'METRICS32 ')]
    if len(log)!=1:raise ValueError((k,r.stderr[-200:]))
    metrics=dict(zip('coefficients nonzero mass_q4 error_q4 corrected_q4 nz_error_q4 nz_corrected_q4 hits2 corrected_hits2'.split(),map(int,log[0]),strict=True))
    value=dict(id=k,restored=sha(r.stdout),different_bytes=0,cmp=0,**metrics)
    save(out/(k+'.trace.json'),value)
    print(k,metrics,flush=True)
    return value
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('src',type=Path);cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,choices=range(1,9),default=8)
    a=cli.parse_args()
    build()
    ref=read(a.out/'paired.json')
    with ProcessPoolExecutor(a.jobs) as pool:
        save(a.out/'trace.json',list(pool.map(trace,[(t,a.src/(t['id']+'.mp3'),a.out,ref[i])
                                                     for i,t in enumerate(read(HERE/'holdout.json'))])))
