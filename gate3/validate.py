"""Validate an already sealed forecast. Fresh encoder, profiler and decoder processes."""
from probe import *
from concurrent.futures import ThreadPoolExecutor
import tempfile
sys.path.insert(0,str(HERE.parent))
from v2 import codec

def audit(t):
    key=t['id']
    data=(src/(key+'.mp3')).read_bytes()
    if sha(data)!=t['sha256']:raise ValueError(key)
    f=predictions[key]
    if not all(f[m]['sha256']==sha(data) for m in ['fast','score']):raise ValueError('identity')
    start=time.perf_counter()
    archive,_=codec.encode(data)
    enc=time.perf_counter()-start
    g,rows,inner,_=measure(data,'audit')
    if archive[76:]!=inner:raise ValueError('Instrumented output mismatch')
    recovered=subprocess.run([sys.executable,str(HERE.parent/'v2/codec.py'),'decode-stdin'],
                            input=archive,capture_output=True,check=True,timeout=900).stdout
    diff=abs(len(data)-len(recovered))+sum(i!=j for i,j in zip(data,recovered))
    if diff or sha(data)!=sha(recovered):raise ValueError('Round trip failed')
    subprocess.run(['cmp',str(src/(key+'.mp3')),'-'],input=recovered,check=True)
    bits={LABELS[int(x[0])]:int(x[1]) for x in rows}
    bits.update(dx_header=76*8,inner_header=11*8,startup=(g[4]-11)*8)
    if sum(bits.values())!=8*len(archive):raise ValueError('Bit ledger mismatch')
    out=dict(id=key,input_bytes=len(data),archive_bytes=len(archive),encoded_sha256=sha(archive),
        recovered_sha256=sha(recovered),different_bytes=diff,encoder_s=round(enc,5),
        match_v2=True,bit_ledger=bits,shadow_gain_bits={LABELS[i]:float(rows[i][5]) for i in range(4,8)})
    print(key,len(archive),'fast',round((f['fast']['predicted_bytes']-len(archive))*100/len(data),4),
          'score',f['score']['predicted_bytes']-len(archive),'ceiling margin',f['score']['v2_ceiling_bytes']-len(archive),flush=True)
    return out

if __name__=='__main__':
    src=Path(sys.argv[1]);forecast=Path(sys.argv[2]);expected=sys.argv[3];dst=Path(sys.argv[4])
    if dst.exists():raise FileExistsError(dst)
    if sha(forecast.read_bytes())!=expected:raise ValueError('The forecast file has changed')
    predictions={row['id']:row for row in json.loads(forecast.read_text())}
    tracks=json.loads((HERE/'holdout.json').read_text())
    if set(predictions)!={t['id'] for t in tracks}:raise ValueError('Incomplete forecast')
    if not (HERE.parent/'v2/dx').is_file():
        subprocess.run(['bash',str(HERE.parent/'v2/make.sh')],check=True)
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(audit,sorted(tracks,key=lambda t:-t['bytes'])))
    with dst.open('x') as out:json.dump(rows,out,indent=2);out.write('\n')
