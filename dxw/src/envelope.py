"""Seal or open a trusted DX63 image. The GGUF graph descriptor is sparse."""
from pathlib import Path
import sys,os,hashlib,json,subprocess,struct,base64
A=Path(__file__).resolve().parent.parent
B=A/'build';data=B/'weights.dx63'
def z(s,de=False):
 return subprocess.check_output(['zstd','-q','-c','-T1','-d' if de else '-12'],input=s)
def enc(x):return base64.b64encode(x).decode()
def dec(x):return base64.b64decode(x,validate=True)
guard=b'DX63END000000000'
def seal():
 with open('bulk/q30.dx62','rb')as src:
  src.seek(-48,2);n=int.from_bytes(src.read(8),'little');assert n<16777216
  src.seek(-48-n,2);d=json.loads(z(src.read(n),True))
  src.seek(16);tok=src.read(d['tokenizer_bytes'])
 idx=(B/'model.idx').read_text()
 with open('build/q30.desc','rb')as f:
  desc=f.read(991936);length=os.fstat(f.fileno()).st_size
 m=dict(parts=d['parts'],pin=d['pin'],config=d['config'],desc=enc(desc),span=length,idx=idx,tokenizer=len(tok))
 meta=z(json.dumps(m,separators=(',',':')).encode())
 n=data.stat().st_size
 assert n==int(idx.splitlines()[-1].split()[4])+int(idx.splitlines()[-1].split()[5])+16
 with data.open('r+b')as dest:
  dest.seek(-16,2);assert dest.read(16)==guard
  dest.write(tok);dest.write(meta);dest.write(struct.pack('<Q',len(meta))+guard)
 return m
def load():
 with open(data,'rb')as f:
  f.seek(-24,2);n=int.from_bytes(f.read(8),'little');assert f.read(16)==guard and 0<n<4000000
  f.seek(-24-n,2);m=json.loads(z(f.read(n),True));t=m['tokenizer'];assert t<20<<20
  f.seek(-24-n-t-16,2);assert f.read(16)==guard;tok=z(f.read(t),True)
 assert m['span']==6172385984
 for name,p in [('config.json',dec(m['config'])),('tokenizer.json',tok)]:
  pin=next(x for x in m['pin']['files'] if x['name']==name)
  assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==pin['blobId']
  (B/name).write_bytes(p)
 (B/'model.idx').write_text(m['idx'])
 with (B/'q30.desc').open('wb')as g:
  g.write(dec(m['desc']));g.truncate(m['span'])
 return m
if __name__=='__main__':
 if sys.argv[1]=='seal':seal()
 m=load()
 if sys.argv[1]=='seal':
  assert dec(m['desc'])==open('build/q30.desc','rb').read(991936)
  idx=m['idx'].splitlines()
  with data.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
  n=data.stat().st_size
  z=dict(file_bytes=n,sha256=sha,file_bpw=8*n/3085938688,parameters=3085938688,matrix_bytes=sum(int(k.split()[5])for k in idx),matrix_params=3085697024)
  z['matrix_bpw']=z['matrix_bytes']*8/z['matrix_params']
  z['payload_bpw']=(z['matrix_bytes']+241664*2)*8/z['parameters']
  z['vs_BF16_pct']=100*(1-n/6171877376)
  print(z);(A/'stats/storage.json').write_text(json.dumps(z,indent=1))
