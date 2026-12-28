import subprocess,json,hashlib
from pathlib import Path
A=Path(__file__).resolve().parent.parent
def block(s,start,n):
 return s.split(start)[-1][:n]
r={}
r['cpu']=block(Path('/proc/cpuinfo').read_text().split('\n\n')[0],'model name',60).split('\n')[0].strip(' :\t')
r['memory']=Path('/proc/meminfo').read_text().splitlines()[0]
r['compiler']=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]
r['flags']=next(l.strip()for l in Path('lab/prev/build/build.ninja').read_text().splitlines()if 'FLAGS = 'in l and '-march=native'in l and '-fopenmp'in l)
r['sources']=json.load(open('lab/prev/src/pin.json'))
r['artifacts']={}
for p in ['lab/prev/clean/ggml-cpu.c','lab/prev/clean/libggml-cpu.a','lab/prev/clean/libllama.a','lab/prev/ref/ggml/src/ggml-cpu/vec.cpp','lab/prev/ref/ggml/src/ggml-cpu/ggml-cpu.c','lab/prev/build/ggml/src/libggml-cpu.a']:
 with open(p,'rb')as f:r['artifacts'][p]=hashlib.file_digest(f,'sha256').hexdigest()
assert not 'dx_multiply' in Path('lab/prev/clean/ggml-cpu.c').read_text()
assert '_mm512_dpbf16_ps' in Path('lab/prev/ref/ggml/src/ggml-cpu/vec.cpp').read_text()
(A/'stats/hardware.json').write_text(json.dumps(r,indent=2))
