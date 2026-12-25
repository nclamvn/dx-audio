"""Single-thread standard-library comparison using the libjxl 0.11 public C ABI."""
import argparse
import ctypes as C
import subprocess
import tempfile
import time
from pathlib import Path
import zstandard as zstd
from bench import check, panel, save, sha

J = C.CDLL("libjxl.so.0.11")
p, n, i = C.c_void_p, C.c_size_t, C.c_int
def bind(name, result, *args):
    f = getattr(J, "Jxl"+name)
    f.restype = result
    f.argtypes = args
    return f

version = bind("EncoderVersion",C.c_uint32)
enc_new = bind("EncoderCreate",p,p)
enc_free = bind("EncoderDestroy",None,p)
frame = bind("EncoderFrameSettingsCreate",p,p,p)
option = bind("EncoderFrameSettingsSetOption",i,p,i,C.c_int64)
metadata = bind("EncoderStoreJPEGMetadata",i,p,i)
add = bind("EncoderAddJPEGFrame",i,p,p,n)
end = bind("EncoderCloseInput",None,p)
emit = bind("EncoderProcessOutput",i,p,C.POINTER(p),C.POINTER(n))
dec_new = bind("DecoderCreate",p,p)
dec_free = bind("DecoderDestroy",None,p)
subscribe = bind("DecoderSubscribeEvents",i,p,i)
feed = bind("DecoderSetInput",i,p,p,n)
close = bind("DecoderCloseInput",None,p)
process = bind("DecoderProcessInput",i,p)
set_jpeg = bind("DecoderSetJPEGBuffer",i,p,p,n)
release = bind("DecoderReleaseJPEGBuffer",n,p)
FULL_IMAGE, JPEG_RECONSTRUCTION = 0x1000, 0x2000

def encode(b):
    enc = enc_new(None)
    check(enc,"encoder")
    try:
        check(metadata(enc,1)==0,"JPEG reconstruction")
        settings = frame(enc,None)
        check(settings and option(settings,0,9)==0,"effort 9")
        check(add(settings,b,len(b))==0,"add JPEG")
        end(enc)
        dst = C.create_string_buffer(2*len(b)+1048576)
        ptr, space = p(C.addressof(dst)), n(len(dst))
        check(emit(enc,C.byref(ptr),C.byref(space))==0,"JXL encode")
        return dst.raw[:len(dst)-space.value]
    finally:
        enc_free(enc)

def decode(b):
    dec = dec_new(None)
    check(dec,"decoder")
    try:
        check(subscribe(dec,FULL_IMAGE|JPEG_RECONSTRUCTION)==0,"events")
        check(feed(dec,b,len(b))==0,"JXL input")
        close(dec)
        dst = C.create_string_buffer(2*len(b)+1048576)
        ready = False
        for _ in range(20):
            event = process(dec)
            if event==0:
                check(ready,"missing JPEG record")
                return dst.raw[:len(dst)-release(dec)]
            if event==JPEG_RECONSTRUCTION:
                check(set_jpeg(dec,dst,len(dst))==0,"JPEG output")
                ready = True
            elif event!=FULL_IMAGE:
                raise ValueError("decode event "+str(event))
        raise ValueError("decode limit")
    finally:
        dec_free(dec)

def measure(f, b):
    start = time.process_time()
    result = f(b)
    return result,round(time.process_time()-start,6)

def compare(data, out):
    check(version()==11002, ("libjxl",version()))
    rows = panel(data)
    out.mkdir(parents=True,exist_ok=False)
    results,times = [],[]
    for item in rows:
        name = item["id"]
        path = data / (name+".jpg")
        src = path.read_bytes()
        row = dict(id=name)
        cpu = dict(id=name)
        for kind in ["zstd","jxl"]:
            if kind=="zstd":
                compress,decompress = zstd.ZstdCompressor(level=19,threads=0).compress,zstd.ZstdDecompressor().decompress
            else:
                compress,decompress = encode,decode
            try:
                coded,t = measure(compress,src)
                restored,u = measure(decompress,coded)
                check(sha(restored)==item["jpeg_sha256"] and restored==src,"byte mismatch")
                subprocess.run(["cmp","--",path,"-"], input=restored,check=True)
            except ValueError as e:
                if kind!="jxl":
                    raise
                print(name,"ERROR",e,flush=True)
                row.update(jxl_bytes=0,jxl_kept=len(src),jxl_cmp=1,jxl_sha256="")
                cpu.update(jxl_enc=0,jxl_dec=0)
                continue
            row.update({kind+"_bytes":len(coded),kind+"_kept":min(len(coded),len(src)),
                        kind+"_cmp":0,kind+"_sha256":sha(coded)})
            cpu.update({kind+"_enc":t,kind+"_dec":u})
        results.append(row)
        times.append(cpu)
    save(out/"baselines.csv",results)
    save(out/"baseline_cpu.csv",times)
    print("libjxl",version(),"Zstandard",zstd.ZSTD_VERSION,"files",len(rows))

if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    compare(args.data,args.output)
