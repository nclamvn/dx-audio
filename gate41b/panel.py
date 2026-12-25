"""Build the V4.1b panel from two pinned public mirrors. No re-encoding."""
import argparse
import csv
import hashlib
import io
import subprocess
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
PIN = {"bsds":"a04b7c6c3a9f0ace74bf205c72a43d32e1c72722",
       "inet":"bc69043e2862758a1906c6a24a792bb28c6bb2ff"}

def check(ok, why):
    if not ok:
        raise ValueError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def thumbnail(image):
    data = image.convert("L").resize((17,16), Image.Resampling.LANCZOS).tobytes()
    return int("".join(str(int(data[i]>data[i+1])) for i in range(272) if i%17!=16),2)

def build(root, dev, dest):
    dest.mkdir(parents=True,exist_ok=False)
    previous = sorted(dev.glob("*.jpg"))
    check(len(previous)==39,"expected 39 development files")
    known = {sha(p.read_bytes()) for p in previous}
    old = [thumbnail(Image.open(p)) for p in previous]
    seen, prints, excluded = set(), [], []
    buf = io.StringIO()
    wr = csv.writer(buf,lineterminator="\n")
    wr.writerow(["id","source","path","size","width","height","mode","hash"])
    for group,commit in PIN.items():
        group_dir = root/group
        head = subprocess.check_output(["git","-C",group_dir,"rev-parse","HEAD"],text=True).strip()
        check(head==commit,group)
        paths = sorted(group_dir.glob("BSDS500/data/images/*/*.jpg" if group=="bsds" else "*.JPEG"))
        check(len(paths)==(500 if group=="bsds" else 1000),"count")
        if group=="inet":
            paths.sort(key=lambda p:sha(("DXJ41b/"+p.name).encode()))
        for p in paths:
            b = p.read_bytes()
            s = sha(b)
            with Image.open(io.BytesIO(b)) as im:
                check(im.format=="JPEG",p.name)
                dh = thumbnail(im)
                px = sha(im.convert("RGB").tobytes())
                if s in known or px in seen or min((dh^h).bit_count() for h in old)<=12:
                    excluded.append(p.name)
                    continue
                name = "%04d"%len(prints)
                wr.writerow([name,group,str(p.relative_to(group_dir)),len(b),im.width,im.height,im.mode,s])
                (dest/(name+".jpg")).write_bytes(b)
                known.add(s)
                seen.add(px)
                prints.append(dh)
            if len(prints)==1000:
                break
    check(len(prints)==1000,"missing inputs")
    print("excluded",excluded,"images",len(prints),"SHA-256",sha(buf.getvalue().encode()))
    return buf.getvalue()

if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root","dev","dest"):
        cli.add_argument(name,type=Path)
    a = cli.parse_args()
    text = build(a.root,a.dev,a.dest)
    (a.dest/"panel.csv").write_text(text)
    if (HERE/"panel.csv").exists():
        check(text==(HERE/"panel.csv").read_text(),"panel drift")
