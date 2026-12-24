"""Build from the hash-checked, unchanged V2 distribution."""
from pathlib import Path
import os,sys,subprocess,shutil,hashlib
here=Path(__file__).resolve().parent
root=here.parent
b=here/'build'
b.mkdir(exist_ok=True)
for row in (root/'V2.sha256').read_text().splitlines():
    h,name=row.split('  ',1)
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=h: raise ValueError(name)
for item in ('upstream','generate.py','tables.hpp'):
    src=root/'v2'/item
    if src.is_dir():shutil.copytree(src,b/item,dirs_exist_ok=True)
    else:shutil.copyfile(src,b/item)
subprocess.run([sys.executable,'generate.py'],cwd=b,check=True)
def sub(a,z,n=1):
    global m
    if m.count(a)!=n:raise ValueError((a,m.count(a)))
    m=m.replace(a,z)
m=(b/'dx.cpp').read_text('latin1')
sub("{ 'D', 'W' }","{ 'D', 'Z' }")
sub('#include "mixer.hpp"','#include "cost.hpp"\n#include "mixer.hpp"')
sub('// --- write PMP header with some basic info ---',
    'cost31::prefix=11+(n_bad_first?1+n_bad_first*(2+8*g_nchannels):0); if(!cost31::scan){')
sub('// --- mute frames, store fix data (only if broken) ---','}')
sub('if ( !pmp_store_unmute_data( str_out ) )','if ( !cost31::scan && !pmp_store_unmute_data( str_out ) )')
m=m.replace('// finalize arithmetic compression','if(cost31::scan)cost31::done();',1)
tag='// --- COEFFICIENTS FINISHED: UPDATE CONTEXT ---'
sub(tag,'dx::finishLine(ch,sbl); '+tag,2)
(b/'dx.cpp').write_text(m,'latin1')
m=(root/'v2/mixer.hpp').read_text()
sub('leftExtra[576]','leftExtra[578]')
sub('N=20','N=52')
sub('struct Mixer {','#include "features.hpp"\nstruct Mixer {\n Extras extra; int used;')
sub('rough=quality;', '''used=20;
    if(!sign)extra.predict(c,bl,p,ratio);
    extra.contexts(ctx,used,c,p,mag,relative,region,bl,ms,ratio,sign,tc,gain,smooth,past);
    rough=quality;''')
sub('for(int k=0;k<N;k++){','for(int k=0;k<used;k++){')
sub('for(int k=0;k<=N;k++){','''if((mode&4) && (base==4 || base==5))err/=2;
    for(int u=0;u<=used;u++){
      int k=u==used?N:u;''')
sub('base=6;ca','used=20;base=6;ca')
sub('signs[pos]=u;','extra.update(channel,bl,pos,u?-valmag:valmag);signs[pos]=u;')
sub('if(!lo){signs[pos]=0;', 'if(!lo){extra.update(channel,bl,pos,0);signs[pos]=0;')
(b/'mixer.hpp').write_text(m)
m=(b/'upstream/aricoder.cpp').read_text()
sub('#include "aricoder.h"','#include "aricoder.h"\n#include "cost.hpp"')
sub('// update steps, low count, high count','if(cost31::scan){cost31::score(s->scale,s->high_count-s->low_count);return;}')
sub('// add bit at last position','if(cost31::scan)exit(8);')
(b/'aricoder.cpp').write_text(m)
subprocess.run([os.getenv('CXX','c++'),'-O3','-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','dx31.tmp'],cwd=b,check=True)
os.replace(b/'dx31.tmp',b/'dx31')
