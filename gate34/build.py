"""Construct the native codec in a separate tree, without modifying V2 through V3.3."""
from pathlib import Path
import os,sys,hashlib,shutil,subprocess
here=Path(__file__).resolve().parent
base=here.parent/'gate32'
out=here/'build'
for d in [base,here.parent/'gate33']:
    for line in (d/'evidence.sha256').read_text().splitlines():
        h,n=line.split('  ',1)
        if hashlib.sha256((d/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
portable='--portable' in sys.argv
if '--quick' not in sys.argv:
    subprocess.run([sys.executable,str(here.parent/'gate33/build.py')]+(['--portable'] if portable else []),check=True)
out.mkdir(exist_ok=True)
shutil.copytree(base/'build/upstream',out/'upstream',dirs_exist_ok=True)
for n in ['dx.cpp','aricoder.cpp','features.hpp','tables.hpp','diagnostic.hpp','cost.hpp']:
    shutil.copyfile(base/'build'/n,out/n)
shutil.copyfile(base/'residual.hpp',out/'residual.hpp')
def rep(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)
s=(out/'features.hpp').read_text()
rep('struct Extras {','struct Extras {\n    bool jointRls;')
rep('rapid=s.rapid[p].score(xt);','if(!jointRls)rapid=s.rapid[p].score(xt);')
rep('s.rapid[p].learn(xt,y,rapid);','if(!jointRls)s.rapid[p].learn(xt,y,rapid);')
(out/'features.hpp').write_text(s)
s=(base/'build/mixer.hpp').read_text()
rep('struct Mixer {','#include "cross.hpp"\nstruct Mixer {\n joint::Pair pair;int frameClass;')
rep('if(!sign)extra.predict(c,bl,p,ratio);','''if(!sign){
        frameClass=frame->nchannels==1?0:1+ms;
        extra.jointRls=c && (joint::paired || (joint::split && ms));
        extra.predict(c,bl,p,ratio);
        pair.predict(c,bl,p,ms,lim,extra);
    }''')
rep('rough=quality;L=oth;', '''if(c)pair.keys(ctx,mag,relative,region,tc,sign,extra);
    if(joint::compact){
        int keep=0;
        for(int i=0;i<used;i++){
            bool omit=sign?(i>=4 && i<16 && i!=6 && i!=8 && i!=13 && i!=15):
                           (i==1||i==4||i==7||i==11||i==12||i==13||i==14||i==15);
            if(!omit)ctx[keep++]=ctx[i];
        }
        used=keep;
    }
    rough=quality;L=oth;''')
for y in ('u?-valmag:valmag','0'):
    a=f'extra.update(channel,bl,pos,{y});'
    rep(a,f'if(extra.jointRls)pair.rls->learn(pair.jx,{y},extra.rapid);'+a)
rep('int len=(used+7)&~7;', '''if(joint::useSlope && joint::paired && channel && base<6){
        int d=joint::compact?12:20;
        int sf=relative?-1:1;
        int h=base>=4?sf*pair.est:abs(pair.est)-16*node-8;
        int z=base>=4?sf*extra.rapid:abs(extra.rapid)-16*node-8;
        x[d+3]=bound(h*12*pair.coh/7,768);
        x[d+4]=bound(z*128/(extra.rapidNoise+4),768);
    }
    int len=(used+7)&~7;''')
rep('if(lab::variant||lab::shadow)trial.update(y);','''if(cost31::scan)joint::ledger.record(frameClass,channel,base>=6?3:base>=4?2:node?1:0,y?pr:65536-pr);
    if(lab::variant||lab::shadow)trial.update(y);''')
(out/'mixer.hpp').write_text(s)
arch=[] if portable else ['-march=x86-64-v4','-mprefer-vector-width=512','-mtune=sapphirerapids']
subprocess.run([os.getenv('CXX','c++'),'-O3',*arch,'-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','dx.tmp'],cwd=out,check=True)
os.replace(out/'dx.tmp',out/'dx34')
