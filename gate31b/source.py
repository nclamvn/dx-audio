"""Read original Huffman payload lengths and compare the final two count1 quadruples."""
from experiment import *
def build():
    d=HERE/'build/build'
    src=(d/'dx.cpp').read_text('latin1')
    src=src.replace('#include "cost.hpp"','#include "cost.hpp"\nstatic long long magn,small,signs31,ext31,quad,lastzero,prevzero,lastocc,prevocc,finalposition,earlierposition,lastseen,earlierseen;')
    src=src.replace('// --- COEFFICIENT DECODING: BIG VALUES ---','int firstbit=huffman->get_count();',1)
    src=src.replace('// --- COEFFICIENT DECODING: SMALL VALUES ---','int lastbig=huffman->get_count();',1)
    i=src.index('// --- COEFFICIENT ENCODING: SMALL VALUES ---')
    j=src.index('dx::finishLine(ch,sbl)',i)
    src=src[:i]+"""
    int sn=0,bn=0,ex=0;
    for(int i=0;i<rlb;++i){
        int which=i<region_bounds[0]?0:i<region_bounds[1]?1:2;
        if(!region_tables[which]){abs[i]=0;continue;}
        bn+=abs[i]>0;
        if(abs[i]==15)ex+=bv_dec_table[int(region_tables[which])].linbits;
    }
    for(int i=rlb;i<granule->sv_bound;++i)sn+=abs[i]!=0;
    magn+=lastbig-firstbit-bn-ex;small+=bitc-lastbig-sn;
    signs31+=sn+bn;ext31+=ex;
    if(granule->sv_bound-rlb>=8){
        int q=granule->sv_bound;
        int f=abs[q-1]+abs[q-2]+abs[q-3]+abs[q-4];
        int a=abs[q-5]+abs[q-6]+abs[q-7]+abs[q-8];
        ++quad;lastzero+=f==0;prevzero+=a==0;lastocc+=f;prevocc+=a;
        if(f==abs[q-4]){++lastseen;finalposition+=abs[q-4];}
        if(a==abs[q-8]){++earlierseen;earlierposition+=abs[q-8];}
    }
    """+src[j:]
    src=src.replace('if(cost31::scan)cost31::done();',r'''fprintf(stderr,"\nRAW %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld\n",magn,small,signs31,ext31,quad,lastzero,prevzero,lastocc,prevocc,finalposition,earlierposition,lastseen,earlierseen);exit(0);''')
    (d/'parse.cpp').write_text(src,'latin1')
    subprocess.run([os.getenv('CXX','c++'),'-O3','-std=gnu++17','-w','-DUNIX','-Iupstream','-I..','-I../..','parse.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','../parse'],cwd=d,check=True)
def parse(t,src,out):
    b=(src/(t['id']+'.mp3')).read_bytes()
    if sha(b).hex()!=t['sha256']:raise ValueError(t['id'])
    p=subprocess.run([str(HERE/'build/parse'),'-np','-'],input=b,capture_output=True,check=True,env=dict(os.environ,DX31_SCORE='1'))
    vals=next(a.split()[1:] for a in p.stderr.splitlines() if a.startswith(b'RAW '))
    names='magnitudes small signs extensions pairs last_zero prev_zero last_ones prev_ones last_success prev_success last_trials prev_trials'.split()
    row=dict(zip(names,map(int,vals)))
    if len(row)!=13 or min(row.values())<0:raise ValueError(t['id'])
    c=read(out/(t['id']+'.CTD.json'))
    if row['signs']!=sum(x['signs'] for x in c['windows']) or row['small']<0:raise ValueError((t['id'],row))
    row['other']=len(b)*8-sum(row[k] for k in names[:4])
    return row
if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:])
    build()
    rows={k:parse(t,src,dst) for k,t in OLD.items()}
    with (dst/'original.json').open('x') as f:json.dump(rows,f,indent=2);f.write('\n')
    print(len(rows))
