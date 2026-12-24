"""Build a separate ledger directly on frozen V2. No V3 features in this binary."""
from pathlib import Path
import hashlib,subprocess,os
here=Path(__file__).resolve().parent
root=here.parent
b=here/'build/build'
for line in (root/'V2.sha256').read_text().splitlines():
    h,n=line.split('  ')
    if hashlib.sha256((root/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
s=(b/'dx.cpp').read_text('latin1').replace('#include "mixer.hpp"','#include "original.hpp"').replace('dx::finishLine(ch,sbl);','')
(b/'original.cpp').write_text(s,'latin1')
m=(root/'v2/mixer.hpp').read_text()
m=m.replace('int y=enc?target:', '''lab::category=base<2?4:base<4?5:base<6?6:7;
    if(base<4&&node==0)++lab::win[lab::window].lines;
    int y=enc?target:''')
(b/'original.hpp').write_text(m)
subprocess.run([os.getenv('CXX','c++'),'-O3','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','-I../..','original.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','../original'],cwd=b,check=True)
