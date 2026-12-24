"""Build the cost profiler in isolation. Do not modify the two frozen codecs."""
from pathlib import Path
import sys, os, shutil, subprocess, hashlib, re
here=Path(__file__).resolve().parent
root=here.parent
out=here/'build'
out.mkdir(exist_ok=True)
for line in (root/'V2.sha256').read_text().splitlines():
    sha,name=line.split('  ',1)
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:raise ValueError(name)
for name in ('tables.hpp','mixer.hpp','generate.py','upstream'):
    f=root/'v2'/name
    if f.is_dir():shutil.copytree(f,out/name,dirs_exist_ok=True)
    else:shutil.copyfile(f,out/name)
subprocess.run([sys.executable,'generate.py'],cwd=out,check=True)
def inject(text,old,new):
    if text.count(old)<1:raise ValueError(old)
    return text.replace(old,new,1)
p=(out/'dx.cpp').read_text('latin1')
lines=p.splitlines(True)
for i,line in enumerate(lines):
    if 'encode_ari( enc,' in line:
        n=i+1
        k=0 if n<3300 else 1 if n<4400 else 2 if 'mod_sfc' in line else 3 if 'mod_svb' in line or 'mod_bvf' in line else 7 if n<4900 else 8
        lines[i]=line.replace('encode_ari( enc,',f'encode_ari( (meter::group={k},enc),')
p=''.join(lines)
p=inject(p,'#include "mixer.hpp"','#include "meter.hpp"\n#include "mixer.hpp"')
p=inject(p,'// --- write PMP header with some basic info ---','''meter::init(g_nframes);
    meter::prefix=11+(n_bad_first?1+n_bad_first*(2+8*g_nchannels):0);
    if(!meter::scan){
    // --- write PMP header with some basic info ---''')
p=inject(p,'// --- mute frames, store fix data (only if broken) ---','}\n // --- mute frames, store fix data (only if broken) ---')
p=inject(p,'if ( !pmp_store_unmute_data( str_out ) )','if ( !meter::scan && !pmp_store_unmute_data( str_out ) )')
p=inject(p,'// finalize arithmetic compression','''meter::group=9;
    if(meter::scan){meter::dump();exit(0);}
    // finalize arithmetic compression''')
p=inject(p,'delete( encoder );','delete( encoder ); meter::dump();')
p=inject(p,'// --- COEFFICIENT DECODING: BIG VALUES ---','int begin_cost = huffman->get_count();\n // --- COEFFICIENT DECODING: BIG VALUES ---')
p=inject(p,'// --- COEFFICIENT ENCODING: SMALL VALUES ---','''int hbits=bitc-begin_cost;
    if(meter::use(frame->n,hbits)){
    // --- COEFFICIENT ENCODING: SMALL VALUES ---''')
i=p.index('// --- COEFFICIENTS FINISHED: UPDATE CONTEXT ---')
p=p[:i]+"""
    }else{
        // Retain the inexpensive match dictionary on unsampled frames.
        auto remember=[&](int j){
            dx::matches[ch].next();
            dx::matches[ch].add(2*abs[j]+(abs[j]?sgn[j]:0));
        };
        for (p=granule->sv_bound-1;p>=rlb;--p)remember(p);
        for (r=2;r>=0;--r){
            rlb=r?region_bounds[r-1]:0;
            if(p<rlb)continue;
            if(!region_tables[r]){p=rlb;continue;}
            for(;p>=rlb;--p)remember(p);
        }
    }
    """+p[i:]
(out/'dx.cpp').write_text(p,'latin1')
f=out/'mixer.hpp'
m=inject(f.read_text(),'if(enc)ar->encode(&s);else ar->decode(&s);','''if(enc){
        meter::group=base<2?4:base<4?5:base<6?6:7;
        if(!meter::scan) meter::alternate(cat,ind,pr,y,confidenceBand,ms);
        ar->encode(&s);
    } else ar->decode(&s);''')
f.write_text(m)
a=(out/'upstream/aricoder.cpp').read_text()
a=inject(a,'#include "aricoder.h"','#include "aricoder.h"\n#include "meter.hpp"')
a=inject(a,'// update steps, low count, high count','''if(meter::scan) {meter::score(s->scale, s->high_count-s->low_count);return;}
    // update steps, low count, high count''')
a=inject(a,'// add bit at last position','++meter::written[meter::group];\n // add bit at last position')
(out/'aricoder.cpp').write_text(a)
subprocess.run([os.getenv('CXX','c++'),'-O3','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','probe.tmp'],cwd=out,check=True)
os.replace(out/'probe.tmp',out/'probe')
