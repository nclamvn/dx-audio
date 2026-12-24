"""Post hoc stereo sensitivity test. Excluded from the primary score."""
from trial import *
from collections import Counter
def modes(data):
    i=0
    if data[:3]==b'ID3':
        i=10+sum(data[6+k]<<(7*(3-k)) for k in range(4))
    c=Counter()
    while i+4<=len(data):
        a,b,d,h=data[i:i+4]
        if a!=255 or b&254!=250 or (d>>2)&3 or d>>4!=9:raise ValueError('expected MPEG1 Layer III 128k 44k1')
        mode=h>>6
        c['ms' if mode==1 and h&32 else ['lr','joint_without_ms','dual','mono'][mode]]+=1
        i+=144000*128//44100+((d>>1)&1)
    if i!=len(data):raise ValueError('end')
    return dict(c)
def prepare(job):
    i,base,src,fresh,out=job
    original=src/(base['source']+'.ogg')
    if sha(original.read_bytes())!=base['source_sha256']:raise ValueError(original)
    k=base['source']+'-LR'
    mp3=out/(k+'.mp3')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(original),'-map','0:a:0','-map_metadata','-1',
                    '-ss',str(base['start']),'-t','30','-ar','44100','-ac','2','-c:a','libmp3lame',
                    '-joint_stereo','0','-b:a','128k',str(mp3)],check=True)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(mp3),'-map','0:a:0','-f','null','-'],check=True)
    raw=mp3.read_bytes()
    t=dict(id=k,source=base['source'],sha256=sha(raw),bytes=len(raw))
    t['modes']={'LR':modes(raw)}
    for cell in ['L2','S2']:
        buf=(fresh/(base['source']+'-'+cell+'.mp3')).read_bytes()
        match=next(x for x in read(HERE/'panel.json')if x.get('cell')==cell and x['source']==base['source'])
        if sha(buf)!=match['sha256']:raise ValueError('control')
        t['modes'][cell]=modes(buf)
    if set(t['modes']['LR'])!={'lr'}:raise ValueError('unexpected joint stereo')
    for stage in ('forecast','paired','reference'):
        result=task((stage,t,out,out,i))
        for m in ('V2','V32','V33','forecast'):
            if m in result:t[m]=result[m]
    return t
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ['src','fresh','out']:cli.add_argument(arg,type=Path)
    cli.add_argument('--jobs',type=int,choices=range(1,7),default=6)
    a=cli.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    ts=[t for t in read(HERE/'panel.json') if t.get('cell')=='L2']
    with ProcessPoolExecutor(a.jobs)as pool:save(a.out/'stereo.json',list(pool.map(prepare,[(i,t,a.src,a.fresh,a.out)for i,t in enumerate(ts)])))
