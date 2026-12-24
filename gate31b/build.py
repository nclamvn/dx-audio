"""Generate all experiments from the frozen sources, outside the old build tree."""
from pathlib import Path
import os,hashlib,subprocess,sys,shutil
here=Path(__file__).resolve().parent
root=here.parent
old=root/'gate31'
for line in (old/'evidence.sha256').read_text().splitlines():
    h,n=line.split('  ')
    if hashlib.sha256((old/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
b=here/'build'
b.mkdir(exist_ok=True)
for n in ['cost.hpp','features.hpp','build.py']:shutil.copyfile(old/n,here/'build'/n)
# The build script lives one level deeper in the diagnostic scratch copy.
s=(old/'build.py').read_text().replace('root=here.parent','root=here.parent.parent')
s=s[:s.index("subprocess.run([os.getenv")]
(b/'generate_base.py').write_text(s)
subprocess.run([sys.executable,str(b/'generate_base.py')],check=True)
out=b/'build'
def replace(s,x,y,n=1):
    if s.count(x)!=n:raise ValueError((x,s.count(x)))
    return s.replace(x,y)
m=(out/'dx.cpp').read_text('latin1')
lines=m.splitlines(True)
for i,line in enumerate(lines):
    if 'encode_ari( enc,' in line:
        n=i+1
        k=0 if n<3300 else 1 if n<4400 else 2 if 'mod_sfc' in line else 3 if 'mod_svb' in line or 'mod_bvf' in line else 7 if n<4900 else 8
        lines[i]=line.replace('encode_ari( enc,',f'encode_ari( (lab::category={k},enc),')
m=''.join(lines)
m=replace(m,'#include "mixer.hpp"','#include "diagnostic.hpp"\n#include "mixer.hpp"')
m=replace(m,'dx::Mixer mixer;', 'dx::Mixer mixer; if(lab::observe) lab::block(frame->n,sbl,frame->stereo_ms);',2)
m=replace(m,'if(cost31::scan)cost31::done();','if(cost31::scan)cost31::done();lab::category=9;')
m=m.replace('delete( encoder );','delete( encoder );lab::dump();',1)
(out/'dx.cpp').write_text(m,'latin1')
s=(b/'features.hpp').read_text()
s=replace(s,'yhat=s.line[p].score(xt);','if(lab::cut)for(int i=0;i<10;i++)if(i!=6&&i!=7)xt[i]=0; yhat=s.line[p].score(xt);')
(b/'features.hpp').write_text(s)
s=(out/'mixer.hpp').read_text()
s=replace(s,'Extras extra; int used;', 'Extras extra; int used,end31;')
s=replace(s,'channel=c;valmag=mag;','channel=c;valmag=mag;end31=lim;')
s=replace(s,'int y=enc?target:(ar->decode_count(&s)<pr);','''lab::Trial trial;
    if(lab::variant||lab::shadow){
       Series &st31=series[channel][bl];
       pr=trial.prepare(cat,pr,relative,st31.now,pos,end31,st31.recent[0]);
    }
    int y=enc?target:(ar->decode_count(&s)<pr);
    if(lab::variant||lab::shadow)trial.update(y);
    if(lab::observe){
        lab::category=base<2?4:base<4?5:base<6?6:7;
        if(base<4 && node==0) ++lab::win[lab::window].lines;
        if((base==4||base==5) && (mode&2))
            lab::outcome(y^relative,valmag,extra.t,extra.yhat,extra.rapid);
    }''')
(out/'mixer.hpp').write_text(s)
s=(out/'aricoder.cpp').read_text()
s=replace(s,'#include "cost.hpp"','#include "cost.hpp"\n#include "diagnostic.hpp"')
s=replace(s,'if(cost31::scan)exit(8);','if(cost31::scan)exit(8);if(lab::observe)lab::bit();')
(out/'aricoder.cpp').write_text(s)
subprocess.run([os.getenv('CXX','c++'),'-O3','-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','-I../..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','../lab.tmp'],cwd=out,check=True)
os.replace(b/'lab.tmp',b/'lab')
