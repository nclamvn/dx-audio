"""Cross-check the chosen width by posterior updates on each actual group."""
from concurrent.futures import ProcessPoolExecutor
import argparse,csv,io,math,os,subprocess,hashlib
from observe import H,read,check,Path
B=H/'build'

# Reuse only the feature/likelihood code and the trace reader. Replace the
# entire batch aggregator with a streaming calculation in log space.
posterior=r"""
struct Bank {
    double post[37]{};
    long double gain=0;
    Bank(){fill(post,post+37,-log2(37.));}
    void observe(const Vec& r){
        int k=1;
        for(int j=1;j<=6;j++){
            for(double a:{1./4096,1./256,1./16,.25,.5,.9375}){
                double t=r[j];
                double log_ratio=t>0?t+log2(a+(1-a)*exp2(-t)):log1p(a*expm1(t*log(2.)))/log(2.);
                post[k++]+=log_ratio;
            }
        }
        double hi=*max_element(post,post+37);
        double sum=0;
        for(double v:post)sum+=exp2(v-hi);
        double d=hi+log2(sum);
        gain+=d;
        for(double& v:post)v-=d;
    }
    void finish(Result& r,int)const{r.causal+=double(gain);}
};
"""
def build():
    B.mkdir(exist_ok=True)
    s=(H/'model.hpp').read_text()
    (B/'stream.hpp').write_text(s[:s.index('struct Bank {')]+posterior+s[s.index('struct Trial {'):])
    s=(H/'score.cpp').read_text().replace('"model.hpp"','"stream.hpp"').replace('{4,8,16,32}','{32}')
    s=s[:s.index('        require(r.count>0')]+'''        cout<<r.count<<','<<r.causal<<'\\n';
    }
'''+s[s.index('    return 0;'):]
    (B/'stream.cpp').write_text(s)
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-ffp-contract=off','stream.cpp','-o','stream'],cwd=B,check=True)

def job(t):
    root,o,r=t
    k=o['id']
    p=root/(k+'.trace')
    with p.open('rb')as f:check(hashlib.file_digest(f,'sha256').hexdigest()==o['trace'],k)
    count,score=subprocess.check_output([B/'stream',p],text=True).splitlines()[-1].split(',')
    err=abs(float(score)-float(r['causal']))
    check(k==r['id'] and r['groups']==count and err<.001,k)
    return (k,count,score,format(err,'.10g'))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('traces',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    a=cli.parse_args()
    build()
    with (H/'scores.csv').open()as f:rows=[r for r in csv.DictReader(f)if r['width']=='32']
    jobs=[(a.traces,o,r)for o,r in zip(read(H/'observed.json'),rows,strict=True)]
    print('id,groups,online_bits,abs_error_bits',flush=True)
    with ProcessPoolExecutor(a.jobs)as pool:
        for row in pool.map(job,jobs):print(*row,sep=',',flush=True)
