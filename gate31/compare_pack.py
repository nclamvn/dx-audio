"""Secondary reference, packMP3 v1.0g, native format including its own header."""
from pathlib import Path
import json,hashlib,subprocess,time,sys
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def call(data):
    t=time.perf_counter()
    b=subprocess.run([str(here.parent/'v2/packMP3'),'-np','-'],input=data,capture_output=True,timeout=600,check=True).stdout
    return b,round(time.perf_counter()-t,5)
def run(t,src):
    p=src/(t['id']+'.mp3')
    b=p.read_bytes()
    if sha(b)!=t['sha256']:raise ValueError(t['id'])
    a,enc=call(b)
    z,dec=call(a)
    if not a.startswith(b'MS') or z!=b:raise ValueError(t['id'])
    subprocess.run(['cmp',str(p),'-'],input=z,check=True)
    return dict(id=t['id'],input_bytes=len(b),stored_bytes=len(a),sha256=sha(b),archive_sha256=sha(a),
                restored_sha256=sha(z),restored_bytes=len(z),different_bytes=0,encode_s=enc,decode_s=dec)
if __name__=='__main__':
    dest=Path(sys.argv[2])/'packMP3.json'
    if dest.exists():raise FileExistsError(dest)
    subprocess.run(['bash',str(here.parent/'v2/make.sh'),'packMP3'],check=True)
    rows=[run(t,Path(sys.argv[1])) for t in json.loads((here/'holdout.json').read_text())]
    with dest.open('x') as f:json.dump(rows,f,indent=2);f.write('\n')
    print(len(rows),sum(r['stored_bytes'] for r in rows))
