"""Preflight controls generated independently of the locked panels."""
from pathlib import Path
import argparse
import io
import random
import subprocess
import tempfile
import struct
import zlib
from PIL import Image

def check(condition, message):
    if not condition:
        raise ValueError(message)

def images():
    rng = random.Random(20261226)
    im = Image.frombytes("RGB", (121,83),rng.randbytes(121*83*3))
    for j in range(3):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=84, subsampling=j, optimize=j==2, restart_marker_blocks=5)
        yield "sampling"+str(j), buf.getvalue(), True
    for j, obj in enumerate([im.convert("L"), Image.new("L",(1,1),128),
                             Image.new("RGB",(35,19),"black"),im]):
        buf = io.BytesIO()
        obj.save(buf, "JPEG", quality=94, optimize=True)
        b = buf.getvalue()
        if j==3:
            b = b[:2] + b"\xff\xfe\x00\x08hello!" + b[2:] + b"trailing\xff\x00\x01"
        yield ["gray","one","constant","metadata"][j], b, True
    buf = io.BytesIO()
    im.save(buf, "JPEG", progressive=True)
    yield "progressive", buf.getvalue(), False
    yield "short", b"\xff\xd8\xff\xdb\x00", False

def controls(binary, root):
    total = errors = 0
    for name,data,supported in images():
        raw = root / name
        raw.write_bytes(data)
        for mode,tag in [("pack",2),("flat",1)]:
            base = name + mode
            packet = root / (base+".dxj")
            out = root / (base+".out")
            r = subprocess.run([binary,mode,raw,packet], check=True, capture_output=True)
            check(int(r.stdout.split()[0])==(tag if supported else 0), (base,r.stderr))
            subprocess.run([binary,"unpack",packet,out], check=True)
            check(data==out.read_bytes(), base)
            total += 1
            b = packet.read_bytes()
            bad_hash = bytearray(b[:-4])
            bad_hash[24] ^= 1
            bad_hash += struct.pack("<I",zlib.crc32(bad_hash))
            for damage in (b[:-1],b+b"x",b"X"+b[1:],bad_hash):
                packet.write_bytes(damage)
                dst = root / "invalid"
                r = subprocess.run([binary,"unpack",packet,dst],capture_output=True)
                check(r.returncode==1 and not dst.exists() and r.stderr.startswith(b"dxj:"), base)
                errors += 1
    print("PASS",total,"round trips,",errors,"damaged packets rejected")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("binary",type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        controls(p.parse_args().binary.resolve(), Path(tmp))
