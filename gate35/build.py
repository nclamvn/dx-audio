"""Build an isolated observation copy of the V3.3 decoder. No V3.5 coder."""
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
patch('mixer.hpp','struct Mixer {','''namespace tap {
struct Observer {
    FILE* f;
    long long lines=0,coeff=0,events=0;
    double bits=0;
    Observer(){const char* n=getenv("DX35_OUT"); if(!n || !(f=fopen(n,"wbx"))) exit(122);}
    void item(int tag,int y,unsigned freq){
        unsigned char a[4]={(unsigned char)tag,(unsigned char)y,(unsigned char)freq,(unsigned char)(freq>>8)};
        if(fwrite(a,4,1,f)!=1)exit(123);
    }
    ~Observer(){
        if(fclose(f))abort();
        fprintf(stderr,"\\nOBS35 %lld %lld %lld %.10f\\n",lines,coeff,events,bits);
    }
};
static Observer o;
}
struct Mixer {''')
patch('dx.cpp','mod_sgc = mod_sgn[ch][flags]; dx::Mixer mixer; if(lab::observe) lab::block(frame->n,sbl,frame->stereo_ms); \n\t\t\t\t\n\t\t\t\t// --- COEFFICIENT DECODING: SMALL VALUES ---',
'''mod_sgc = mod_sgn[ch][flags]; dx::Mixer mixer;
                dx::tap::o.item(255,ch+2*sbl+4*frame->stereo_ms+8*(frame->nchannels==1),granule->sv_bound);
                ++dx::tap::o.lines;
                // --- COEFFICIENT DECODING: SMALL VALUES ---''')
patch('mixer.hpp','if(!c)leftExtra[p]=0;', '''tap::o.item(254,table,p);++tap::o.coeff;
       if(!c)leftExtra[p]=0;''')
patch('mixer.hpp','choice.update(y,x,len);','''if(!enc && base<6){
        unsigned freq=y?pr:65536-pr;
        tap::o.item(base>=4?15:node,base>=4?(y^relative):y,freq);
        ++tap::o.events;
        tap::o.bits+=std::log2(65536./freq);
    }
    choice.update(y,x,len);''')
patch('aricoder.cpp','void aricoder::decode( symbol* s )\n{','''struct All35 {
    long long n=0;double bits=0;unsigned peak=0; unsigned long long total=0;
    ~All35(){fprintf(stderr,"\\nALL35 %lld %.10f %u %llu\\n",n,bits,peak,total);}
};
static All35 audit35;
void aricoder::decode( symbol* s )
{
    unsigned f=s->high_count-s->low_count;
    ++audit35.n; audit35.total+=s->scale;
    if(s->scale>audit35.peak)audit35.peak=s->scale;
    audit35.bits+=std::log2(double(s->scale)/f);''')
# Refuse the encode direction in this diagnostic binary.
patch('aricoder.cpp','if(cost31::scan){cost31::score(s->scale,s->high_count-s->low_count);return;}','exit(124);')
flags=[] if '--portable' in sys.argv else ['-march=x86-64-v4','-mprefer-vector-width=512','-mtune=sapphirerapids']
subprocess.run([os.getenv('CXX','c++'),'-O3','-ffp-contract=off','-std=gnu++17','-w','-DUNIX','-Iupstream','-I.',*flags,'dx.cpp','aricoder.cpp','upstream/bitops.cpp','upstream/huffmp3.cpp','-o','observe'],cwd=B,check=True)
