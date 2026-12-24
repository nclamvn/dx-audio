"""Validate the panel without an internet connection. No MP3 is stored in Git."""
import argparse,hashlib,json,subprocess
from pathlib import Path
from collections import Counter
from urllib.parse import quote

HERE=Path(__file__).resolve().parent
PIN='706d2fd8fc1f391fcba79ebe53915f87cd97ceaf7fad0b1ef8c88e72d1f74bfa'
REV='cf011c7016595833b550a88ff127f089188b25f8'
PREVIOUS=['benchmark/tracks.json','gate3/holdout.json','gate31/holdout.json',
          'gate31b/panelA.json','gate31b/panelB.json','gate32/holdout.json',
          'gate33/panel.json','gate33/stereo.json']

def need(ok,context):
    if not ok:raise ValueError(context)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def panel():
    raw=(HERE/'panel.json').read_bytes()
    need(digest(raw)==PIN,'manifest')
    records=json.loads(raw)
    old={s['sha256']for name in PREVIOUS for s in json.loads((HERE.parent/name).read_bytes())}
    h={v['sha256']for v in records}
    need(len(h)==len(records)==10 and h.isdisjoint(old),'reuse')
    need(len({v['frames_hash']for v in records})==10,'duplicate MPEG stream')
    need(len({v['id']for v in records})==10,'duplicate id')
    for r in records:
        need(r['id']==r['path'].split('/')[0].lower() and r['rank']==0,'selection')
        need(r['url']=='https://raw.githubusercontent.com/0lhi/FreePD/'+REV+'/'+quote(r['path']),'provenance')
        need(r['channels']==2 and r['license']=='CC0-1.0' and r['codec_name']=='mp3','eligibility')
    return records

def frames(b):
    pos=0
    if b[:3]==b'ID3':
        pos=10+sum(b[6+j]<<(21-7*j)for j in range(4))
    start=pos
    modes=Counter()
    rates=set()
    while pos+4<=len(b):
        a,q,c,h=b[pos:pos+4]
        if a!=255 or q&254!=250:break
        need((c>>2)&3!=3 and 1<=c>>4<=14,'reserved field')
        sr=[44100,48000,32000][(c>>2)&3]
        br=[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320][c>>4]
        ch=h>>6
        modes['ms' if ch==1 and h&32 else ['lr','lr','dual','mono'][ch]]+=1
        rates.add(br)
        pos+=144000*br//sr+(c>>1&1)
    need(pos<=len(b) and len(modes)>0,'invalid frame')
    return dict(modes=dict(modes),bitrates=sorted(rates),prefix=start,suffix=len(b)-pos,
                frames_hash=digest(b[start:pos]))

def verify(folder,tree=None):
    if tree:
        catalog=json.loads(tree.read_bytes())
        need(catalog['sha']==REV,'FreePD snapshot')
        paths=[v for v in catalog['tree'] if v['path'].endswith('.mp3')and v['size']>=500000]
        need(len({p['path'].split('/')[0]for p in paths})==10,'groups')
    for r in panel():
        k=r['id']
        path=folder/(k+'.mp3')
        b=path.read_bytes()
        need(len(b)==r['bytes'] and digest(b)==r['sha256'],k)
        if tree:
            eligible=[p for p in paths if p['path'].split('/')[0].lower()==k]
            winner=min(eligible,key=lambda p:(max(0,p['size']-2000000),digest(('DX34/'+p['path']).encode())))
            need(winner['path']==r['path'] and winner['size']==len(b),k)
            blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            need(winner['sha']==blob,'git blob')
        for tag,val in frames(b).items():need(val==r[tag],(k,tag))
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-map','0:a:0','-f','null','-'],check=True)
        print(k,'OK',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--tree',type=Path)
    a=cli.parse_args()
    verify(a.folder,a.tree)
