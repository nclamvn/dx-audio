from pathlib import Path
import math,re
z=Path('upstream/packmp3.cpp').read_bytes().decode('latin1')
def sub(a,b,n):
    global z
    if z.count(a)!=n:raise ValueError(a)
    z=z.replace(a,b)
def gen():
    def arr(n,x):return 'static const int '+n+'[]={'+','.join(str(v) for v in x)+'};\n'
    return arr('lncount',[round(256*math.log(i+0.25)) for i in range(1024)])+arr('sigmoid',[max(1,min(65535,round(65536/(1+math.exp(-i/256))))) for i in range(-3072,3073)])
if not Path('tables.hpp').exists():Path('tables.hpp').write_text(gen())
sub("{ 'M', 'S' }","{ 'D', 'W' }",1)
sub('#define INTERN static','#include "mixer.hpp"\n#define INTERN static',1)
sub('mod_sgc = mod_sgn[ch][flags];','mod_sgc = mod_sgn[ch][flags]; dx::Mixer mixer; ',2)
for m,t,kind in [('mod_abc','(int)region_tables[r]','abs'),('mod_asc','32+(int)granule->select_htabB','abs'),('mod_sgc','34','sgn')]:
    if kind=='abs':
        sub('shift_model( '+m+', '+('ctx_pat' if m=='mod_asc' else 'ctx_abs')+', ctx_h_abs[p] );','',2)
    else:sub('shift_model( mod_sgc, ctx_h_abs[p], ctx_h_sgn[p] );','',4)
    for en in (False,True):
        src='encode_ari( enc, '+m+', '+kind+'[p] );' if en else kind+'[p] = decode_ari( dec, '+m+' );'
        arg=('abs[p]' if kind=='sgn' else '0')
        call='mixer.start(ch,flags,p,granule->sv_bound,'+t+','+arg+',ctx_h_abs[p],ctx_abs,ctx_h_sgn[p],abs,ctx_h_abs,ctx_h_sgn,frame,gr,scf_l_long,i_samplerate,'+str(kind=='sgn').lower()+');'
        call+='\n              '+('' if en else kind+'[p] = ')+'mixer.code<'+str(en).lower()+'>(' +('enc,'+kind+'[p]' if en else 'dec,0')+','+t+','+str(kind=='sgn').lower()+');'
        sub(src,call,2 if kind=='sgn' else 1)

for enc in [True,False]:
    i=z.index('mod_lnc->shift_context( ctx_h_len[p] );',z.index('mod_sgc = mod_sgn[ch][flags];',0 if enc else z.index('mod_lnc->shift_context( ctx_h_len[p] );')+1))
    end=z.index('\n\t\t\t\t\t\t\t}',i)
    old=z[i:end]
    assert ('encode_ari' if enc else 'decode_ari') in old
    act='mixer.extension<true>(enc,lbt[p],linbits);' if enc else 'lbt[p]=mixer.extension<false>(dec,0,linbits); len[p]=BITLEN8192P(lbt[p]);'
    z=z[:i]+'if(ch && !mixer.ms && mixer.L==15){'+act+'}else{\n'+old+'\n} if(!ch)dx::leftExtra[p]=lbt[p];'+z[end:]
Path('dx.cpp').write_bytes(('// DX-Audio V2: changed entropy model and stream signature, 24 Dec 2026. LGPL-3.0-or-later.\n'+z).encode('latin1'))
