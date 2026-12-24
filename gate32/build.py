"""Create a private working copy from the frozen V3.1b generator."""
from pathlib import Path
import subprocess,sys,shutil,os
here=Path(__file__).resolve().parent
ref=here.parent/'gate31b'
b=here/'build'
if '--quick' not in sys.argv:
    subprocess.run([sys.executable,str(ref/'build.py')],check=True)
shutil.copytree(ref/'build'/'build',b,dirs_exist_ok=True)
for n in ['cost.hpp','features.hpp']:
    shutil.copyfile(ref/'build'/n,b/n)
d=(ref/'diagnostic.hpp').read_text()
for k,v in [('OBSERVE','false'),('CUT','false'),('SHADOW','false'),('PROFILE','3')]:
    d=d.replace(f'param("{k}")',v)
(b/'diagnostic.hpp').write_text(d)
f=(b/'features.hpp').read_text().splitlines()
f[2]='static constexpr int mode=7;'
(b/'features.hpp').write_text('\n'.join(f)+'\n')
p=b/'mixer.hpp'
s=p.read_text()
def rep(a,z):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,z)
rep('N=52','N=56')
rep('struct Mixer {','#include "residual.hpp"\nstruct Mixer {\n Residual32 residual;')
rep('rough=quality;', '''if(variant32){
        if(!sign)residual.predict(c,bl,p,lim,extra);
        residual.contexts(ctx,used,mag,relative,region,sign,bl);
    }
    rough=quality;''')
for v in ('u?-valmag:valmag','0'):
    st=f'extra.update(channel,bl,pos,{v});'
    rep(st,f'if(variant32)residual.learn({v},extra.yhat);'+st)
# Separate the arithmetic and the memory-scattered counter updates.
rep('''for(int u=0;u<=used;u++){
      int k=u==used?N:u;''','''w[N]+=err*256/2048;w2[N]+=err*256/1024;
    w3[N]+=err*256/1024;w4[N]+=err*256/2048;
    for(int k=0;k<used;k++){''')
rep('if(k==N)break;', '''}
    for(int k=0;k<used;k++){''')
# Count and log-odds are one cache access. Keep exactly V2's rescaling.
rep('struct Count { uint16_t c[2]; };','''struct Count {
    unsigned char c[2]; short logit;
    void learn(int y){
        if(++c[y]>=255){c[0]>>=1;c[1]>>=1;}
        logit=lncount[c[1]]-lncount[c[0]];
    }
};''')
rep('lncount[r->c[1]]-lncount[r->c[0]]','r->logit')
rep('if(++r->c[y]>=255){r->c[0]>>=1;r->c[1]>>=1;}','r->learn(y);')
rep('int x[N+1];Count* state[N];','alignas(64) int x[N+1];Count* state[N];')
rep('''       sum+=int64_t(x[k])''','''    }
    for(int k=0;k<used;k++){
       sum+=int64_t(x[k])''')
rep('static int64_t weights[4096][N+1];','alignas(64) static int64_t weights[4096][N+8];')
rep('int64_t* w=','int64_t* __restrict w=')
for i in range(2,5):rep(f'int64_t* w{i}=',f'int64_t* __restrict w{i}=')
# Work on independent rows together, in original dot-product order.
fp=b/'features.hpp'
h=fp.read_text()
i=h.index('        for(int i=0;i<D;++i){\n            double v=0;')
j=h.index('        ++n;error',i)
h=h[:i]+'''        for(int i=0;i<D;i++)u[i]=0.;
        for(int j=0;j<D;j++)
            for(int i=0;i<D;i++)u[i]+=P[j][i]*x[j];
        for(int i=0;i<D;i++){d+=u[i]*x[i];e-=w[i]*x[i];}
        double inv=1./d,g[D];
        for(int i=0;i<D;i++){g[i]=u[i]*inv;w[i]+=g[i]*e;}
        for(int i=0;i<D;i++)
            for(int j=0;j<D;j++){
                double step=i>=j?g[i]*u[j]:u[i]*g[j];
                P[i][j]=(P[i][j]-step)*(shortTerm?16./13.:64./61.);
            }
'''+h[j:]
fp.write_text(h)
rep('residual.contexts(ctx,used,mag,relative,region,sign,bl);','''residual.contexts(ctx,used,mag,relative,region,sign,bl);
        if(variant32&8){
            int d=sign?12:6;
            // Compact the bank while keeping the match keys and all residual keys.
            int j=0;
            for(int k=0;k<used;k++){
                bool skip=sign?(k<16 && k!=0 && k!=6 && k!=8 && k!=15):
                      (k==4||k==9||k==12||k==14||k==15||k==17);
                if(!skip)ctx[j++]=ctx[k];
            }
            used-=d;
        }''')
rep('    for(int k=0;k<used;k++){\n       sum+=','''    if((variant32&4) && base<6){
       int mu=residual.mu,sd=residual.sigma+6,sg=relative?-1:1;
       int diff=abs(mu)-16*node-8;
       if(base>=4){
          x[0]=bound(sg*mu*384/sd,960);
          x[1]=bound(sg*mu*valmag*2048/(sd*sd),960);
          x[2]=bound(sg*extra.yhat*384/sd,960);
          x[3]=bound(sg*extra.rapid*384/sd,960);
       }else{
          x[used-2]=bound(diff*384/sd,960);
          x[used-1]=bound((abs(extra.yhat)-16*node-8)*384/sd,960);
       }
    }
    for(int k=0;k<used;k++){
       sum+=''')
# An experimental lean version moves continuous features into four sign slots
# and two magnitude slots. No history counts are needed in those slots.
rep('if(variant32&8){','''if(variant32&16){
            if(sign){
                ctx[4]=ctx[6];ctx[5]=ctx[8];ctx[6]=ctx[13];ctx[7]=ctx[15];
                for(int k=8;k<used-8;k++)ctx[k]=ctx[k+8];
                used-=8;
            }else if(!c){
                ctx[4]=ctx[used-4];ctx[14]=ctx[used-3];used-=2;
            }
        }else if(variant32&8){''')
rep('int64_t sum=0;\n    for(int k=0;k<used;k++){','''int64_t sum=0;
    int from=(variant32&4) && (base==4||base==5)?4:0;
    int to=(variant32&4) && base<4?used-2:used;
    for(int k=from;k<to;k++){''')
rep('for(int k=0;k<used;k++){\n      Count *r=', 'for(int k=from;k<to;k++){\n      Count *r=')
# Cut down tail handling for the two dense loops, padding with zero inputs.
rep('    for(int k=0;k<used;k++){\n       sum+=','''    int len=(used+7)&~7;
    for(int k=used;k<len;k++)x[k]=0;
    for(int k=0;k<len;k++){
       sum+=''')
rep('for(int k=0;k<used;k++){\n      int update=', 'for(int k=0;k<len;k++){\n      int update=')
p.write_text(s)
arch=[] if '--portable' in sys.argv else ['-march=x86-64-v4','-mprefer-vector-width=512','-mtune=znver4']
subprocess.run([os.getenv('CXX','c++'),'-O3',*arch,'-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','dx32.tmp'],cwd=b,check=True)
os.replace(b/'dx32.tmp',b/'dx32')
