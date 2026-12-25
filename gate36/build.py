"""Build an isolated observation copy of the V3.3 decoder. No V3.6 coder."""
import hashlib,os,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
B=H/'build'
D=H.parent/'gate33'
for line in (D/'evidence.sha256').read_text().splitlines():
    h,n=line.split('  ',1)
    if hashlib.sha256((D/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
if '--quick' not in sys.argv:
    subprocess.run([sys.executable,str(D/'build.py'),'--portable'],check=True)
B.mkdir(exist_ok=True)
for path in (D/'build').iterdir():
    if path.suffix in ('.cpp','.hpp'):shutil.copyfile(path,B/path.name)
shutil.copyfile(D/'switch.hpp',B/'switch.hpp')
shutil.copytree(D/'build/upstream',B/'upstream',dirs_exist_ok=True)
def patch(name,a,b):
    f=B/name
    s=f.read_text('latin1')
    if s.count(a)!=1:raise ValueError((name,a))
    f.write_text(s.replace(a,b),'latin1')
shutil.copyfile(H/'tap.hpp',B/'tap.hpp')
# Decoder line numbers refer to the SHA-pinned V3.3 build, before insertion.
# The first value is a field id, followed by alphabet size, channel and
# up to 8 descriptors already determined by the unmodified decoder.
pre='granule->global_gain,granule->slength,granule->block_type'
reg='granule->big_val_pairs,granule->region0_size,granule->region1_size'
loc='ch+2*sbl+4*frame->stereo_ms'
ext='p,linbits,ctx_h_len[p],mixer.gain,mixer.band,mixer.rough,sgn[p],(ch?int(dx::leftExtra[p]):0)'
fields={
 3265:'1,257',3286:'2,257',3439:'3,256',3445:'3,256,0,bit',
 3566:'4,32,ch',3572:'4,32,ch,bit',3587:'5,4,ch,ctx',
 3679:'6,256,0,last,granule0->block_type,granule0->n',
 3690:'6,256,1,granule0->global_gain,granule1->block_type,granule1->n',
 3770:'7,16,ch,granule->global_gain,granule->block_type,granule->n',
 3826:'8,2,0,ctx,frame->granules[0][0]->global_gain,frame->granules[g_nchannels-1][0]->global_gain',
 4017:f'10,16,ch,{pre},granule->big_val_pairs,s_r2,granule->n',
 4021:f'11,8,ch,{pre},granule->big_val_pairs,s_r2,granule->n,s_r0',
 4071:f'12,32,ch,{pre},{reg},granule->n',
 4075:f'13,32,ch,{pre},{reg},granule->n,t_r0',
 4080:f'14,32,ch,{pre},{reg},granule->n,t_r0*32+t_r1',
 4085:f'15,2,ch,{pre},{reg},granule->n,t_r0*32+t_r1',
 4170:f'16,16,ch,{pre},{reg},granule->n,granule->next->slength',
 4250:f'17,2,ch,{pre},{reg},granule->n,granule->share',
 4331:f'18,2,ch,{pre},{reg},granule->n,granule->preemphasis',
 4406:f'19,8,ch,{pre},{reg},granule->n,sb',
 5361:f'20,1<<sl,{loc},p,ctx_scf,scf_prev[p],granule->global_gain,granule->slength,granule->big_val_pairs,granule->n,granule->coarse_scalefactors*2+granule->preemphasis',
 5388:f'21,1<<sl,{loc},p,ctx_scf,scf_prev[p],granule->global_gain,granule->slength,granule->big_val_pairs,granule->n,i',
 5406:f'22,146,{loc},{pre},{reg},granule->n,granule->region_table[1]*32+granule->region_table[2]',
 5413:f'23,289,{loc},{pre},{reg},granule->n',
 5481:f'24,linbits+1,{loc},{ext}',
 5485:f'25,2,{loc},p,linbits,len[p],i,lbt[p],mixer.gain,mixer.band,sgn[p]',
 5577:f'27,16,{loc},n,ctx_nst,granule->global_gain,granule->slength,granule->big_val_pairs',
 5582:f'28,2,{loc},n,ctx_bst',
 5627:'29,16,0,frame->main_size,bitrate_pred[frame->main_size],frame->bit_reservoir',
 5647:'30,256,0,n,ctx_aux,frame->main_size,bitres',
 5665:'31,2,0,n,frame->main_size,frame->aux_size',
 5675:'26,2,0,n,i,ctx_pad,frame->aux_size'
}
for k in [4013,4045,4060]:fields[k]=f'9,289,ch,{pre},granule->n'
import re
p=B/'dx.cpp'
s=p.read_text('latin1').splitlines(keepends=True)
for k,v in fields.items():
    s[k-1],count=re.subn(r'decode_ari\( dec, \w+ \)',lambda m:'tap36::t.emit('+m[0]+','+v+')',s[k-1])
    if count!=1:raise ValueError((k,count))
p.write_text('#include "tap.hpp"\n'+''.join(s),'latin1')
patch('mixer.hpp','int valmag,look','int extbits36,extprefix36; int valmag,look')
patch('mixer.hpp','out|=bit<enc>(ar,(value>>j)&1,j)<<j;', 'extbits36=bits;extprefix36=out;out|=bit<enc>(ar,(value>>j)&1,j)<<j;')
patch('mixer.hpp','if(enc)ar->encode(&s);else ar->decode(&s);','''if(enc)ar->encode(&s);else {
       ar->decode(&s);
       if(base<6)tap36::t.close(0);
       else tap36::t.emit(y, 32,2,channel+2*bl+4*ms,
                           pos,extbits36,node,extprefix36,leftExtra[pos],ratio,gain,band);
    }''')
patch('aricoder.cpp','void aricoder::decode( symbol* s )\n{','''#include "tap.hpp"
void aricoder::decode( symbol* s )
{
    tap36::t.read(s->scale,s->high_count-s->low_count);''')
patch('aricoder.cpp','if(cost31::scan){cost31::score(s->scale,s->high_count-s->low_count);return;}','exit(124);')
flags=[] if '--portable' in sys.argv else ['-march=x86-64-v4','-mprefer-vector-width=512','-mtune=sapphirerapids']
subprocess.run([os.getenv('CXX','c++'),'-O3','-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I.',*flags,'dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','observe'],cwd=B,check=True)
