"""Build V3.3 from a checked, separate copy of V3.2."""
from pathlib import Path
import shutil,os,subprocess,sys,hashlib
here=Path(__file__).resolve().parent
parent=here.parent/'gate32'
b=here/'build'
for entry in (parent/'evidence.sha256').read_text().splitlines():
    h,n=entry.split('  ',1)
    if hashlib.sha256((parent/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
portable='--portable' in sys.argv
if '--quick' not in sys.argv:
    subprocess.run([sys.executable,str(parent/'build.py')]+(['--portable'] if portable else []),check=True)
b.mkdir(exist_ok=True)
shutil.copytree(parent/'build'/'upstream',b/'upstream',dirs_exist_ok=True)
for name in ['dx.cpp','aricoder.cpp','tables.hpp','diagnostic.hpp','features.hpp','cost.hpp','mixer.hpp']:
    shutil.copyfile(parent/'build'/name,b/name)
shutil.copyfile(parent/'residual.hpp',b/'residual.hpp')
s=(b/'mixer.hpp').read_text()
def rep(x,y):
    global s
    if s.count(x)!=1:raise ValueError(x)
    s=s.replace(x,y)
rep('struct Mixer {','#include "switch.hpp"\nstruct Mixer {')
rep('int y=enc?target:(ar->decode_count(&s)<pr);','''sw::Choice choice;
    pr=choice.propose(cat,node,base,pr,idx,ca,ind,band,extra.qual,residual.sigma,residual.conf,
                      valmag,rough,ms,bl,x,len,pos,relative,ratio,extra,residual);
    int y=enc?target:(ar->decode_count(&s)<pr);
    choice.update(y,x,len);''')
(b/'mixer.hpp').write_text(s)
arch=[] if portable else ['-march=x86-64-v4','-mprefer-vector-width=512','-mtune=znver4']
subprocess.run([os.getenv('CXX','c++'),'-O3',*arch,'-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','dx.tmp'],cwd=b,check=True)
os.replace(b/'dx.tmp',b/'dx33')
