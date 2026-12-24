"""Independent post-test. Measure per-decision V2 costs and require identical archive hashes."""
from trial import *
import shutil,struct
b=HERE/'build'/'v2_meter'
v=HERE.parent/'v2'
header=r'''
#include <cmath>
#include <cstdio>
namespace stats33 {
struct Observer{
    long long n[4];
    double bits[4];
    void record(int base,int node,int frequency){
        int k=base>=6?3:base>=4?2:node?1:0;
        n[k]++;bits[k]+=std::log2(65536./frequency);
    }
    ~Observer(){
        for(int i=0;i<4;i++)
            fprintf(stderr,"\nV2BIT %d %lld %.8f\n",i,n[i],bits[i]);
    }
};
static Observer observe;
}
'''
def build():
    b.mkdir(parents=True,exist_ok=True)
    for line in (HERE.parent/'V2.sha256').read_text().splitlines():
        h,k=line.split('  ',1)
        if sha((HERE.parent/k).read_bytes())!=h:raise ValueError(k)
    for f in ['generate.py','tables.hpp']:shutil.copyfile(v/f,b/f)
    shutil.copytree(v/'upstream',b/'upstream',dirs_exist_ok=True)
    subprocess.run([sys.executable,'generate.py'],cwd=b,check=True)
    s=(v/'mixer.hpp').read_text()
    marker='if(enc)ar->encode(&s);else ar->decode(&s);'
    if s.count(marker)!=1:raise ValueError('V2 mixer hook')
    (b/'mixer.hpp').write_text(header+s.replace(marker,'if(enc)stats33::observe.record(base,node,y?pr:65536-pr);'+marker))
    subprocess.run([os.getenv('CXX','c++'),'-O3','-w','-std=gnu++11','-DUNIX','-Iupstream','dx.cpp',
                    'upstream/bitops.cpp','upstream/aricoder.cpp','upstream/huffmp3.cpp','-o','meter'],cwd=b,check=True)
def meter(args):
    src,record,pair,forecast=args
    k=record['id']
    raw=(src/(k+'.mp3')).read_bytes()
    if sha(raw)!=record['sha256']:raise ValueError(k)
    p=subprocess.run([str(b/'meter'),'-np','-'],input=raw,check=True,timeout=1000,capture_output=True)
    z=p.stdout
    full=struct.pack('>4sQ32s32s',b'DXV2',len(raw),bytes.fromhex(sha(raw)),bytes.fromhex(sha(z)))+z
    if sha(full)!=pair['V2']['archive']:raise ValueError(k+' V2 replay differs')
    rec={}
    for line in p.stderr.splitlines():
        if not line.startswith(b'V2BIT '):continue
        _,i,n,bits=line.split()
        name=['nonzero','threshold','sign','extension'][int(i)]
        if int(n)!=forecast['forecast']['ledger'][name]['events']:raise ValueError(k+' events')
        rec[name]={'events':int(n),'bits':float(bits)}
    if len(rec)!=4:raise ValueError(k+' missing trace')
    print('matched',k,flush=True)
    return dict(id=k,archive=sha(full),ledger=rec)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('src',type=Path);cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,choices=range(1,9),default=8)
    a=cli.parse_args()
    build()
    jobs=[(a.src,t,p,f)for t,p,f in zip(read(HERE/'panel.json'),read(a.out/'paired.json'),read(a.out/'forecast.json'),strict=True)]
    with ProcessPoolExecutor(a.jobs)as pool:save(a.out/'baseline.json',list(pool.map(meter,jobs)))
