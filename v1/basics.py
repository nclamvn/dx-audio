"""MP3 byte recovery benchmark. Does not decode audio. See README.md."""
import sys,gzip,bz2,lzma,struct,csv,hashlib,subprocess
from pathlib import Path
import zstandard as zs
from concurrent.futures import ThreadPoolExecutor
hash256=lambda b:hashlib.sha256(b).hexdigest()
def split(a):
    off=0
    if a[:3]==b'ID3':
        off=10+sum(k*128**j for j,k in enumerate(a[6:10][::-1]))
    i=off;frames=[]
    while i+36<=len(a) and a[i:i+2]==b'\xff\xfb' and a[i+2]>>2==41 and a[i+3]>>6!=3:
        n=480+(a[i+2]>>1&1)
        if i+n>len(a):break
        frames.append(a[i:i+n]);i+=n
    return a[:off],frames,a[i:]
def transform(parts,mode):
    pre,frames,tail=parts
    cols=[]
    for j in range(36):
        last=0;c=bytearray()
        for f in frames:
            v=f[j]
            c.append(v if mode==0 else (v-last)%256 if mode==1 else v^last)
            last=v
        cols.append(bytes(c))
    body=pre+b''.join(cols)+b''.join(f[36:] for f in frames)+tail
    return struct.pack('>3sBII',b'DXV',mode,len(pre),len(frames))+zs.ZstdCompressor(level=22,write_checksum=True).compress(body)
def inverse(b):
    magic,mode,off,count=struct.unpack('>3sBII',b[:12])
    if magic!=b'DXV' or mode>2:raise ValueError('format')
    body=zs.ZstdDecompressor().decompress(b[12:])
    if len(body)<off+480*count:raise ValueError('truncated')
    i=off+count*36;a=bytearray(body[:off]);last=[0]*36
    for k in range(count):
        for j in range(36):
            v=body[off+count*j+k]
            last[j]=v if mode==0 else (v+last[j])%256 if mode==1 else v^last[j]
        n=480+(last[2]>>1&1)-36
        a.extend(last);a.extend(body[i:i+n]);i+=n
    a.extend(body[i:]);return bytes(a)
def main():
    a=Path(sys.argv[1]).read_bytes()
    parts=split(a)
    cases=[('gzip-9',lambda a:gzip.compress(a,compresslevel=9,mtime=0),gzip.decompress),('bzip2-9',bz2.compress,bz2.decompress),('xz-9e',lambda x:lzma.compress(x,preset=9|lzma.PRESET_EXTREME),lzma.decompress),('zstd-22',zs.ZstdCompressor(level=22).compress,zs.ZstdDecompressor().decompress)]
    if parts[1]:
        for j,name in enumerate(['DX-column','DX-delta','DX-xor']):
            cases.append((name,lambda x,k=j:transform(parts,k),inverse))
    if len(sys.argv)>2:
        def pack(x):
            return subprocess.run([str(Path(sys.argv[2]).resolve()),'-np','-'],input=x,capture_output=True,check=True).stdout
        cases.append(('packMP3',pack,pack))
    def measure(case):
        name,enc,dec=case;b=enc(a);r=dec(b)
        if r!=a:raise ValueError(name+' failed bytewise comparison')
        return [name,len(a),len(b),round(100*(1-len(b)/len(a)),5),0,hash256(r),len(parts[1])]
    w=csv.writer(sys.stdout)
    w.writerow(['method','input_bytes','output_bytes','saved_percent','different_bytes','recovered_sha256','input_frames'])
    with ThreadPoolExecutor(2) as pool:
        for row in pool.map(measure,cases):w.writerow(row)
if __name__=='__main__':main()
