"""Produce forecasts without seeing any archive. Run from the repository root."""
from probe import *
from concurrent.futures import ThreadPoolExecutor

def forecast(t):
    b=(src/(t['id']+'.mp3')).read_bytes()
    if sha(b)!=t['sha256']:raise ValueError(t['id'])
    row=dict(id=t['id'],fast=predict(b,'fast'),score=predict(b,'score'))
    print(t['id'],row['fast']['predicted_bytes'],row['score']['predicted_bytes'],flush=True)
    return row

if __name__=='__main__':
    src=Path(sys.argv[1]);dst=Path(sys.argv[2])
    tracks=json.loads((HERE/'holdout.json').read_text())
    if dst.exists():raise FileExistsError(dst)
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(forecast,sorted(tracks,key=lambda x:-x['bytes'])))
    with dst.open('x') as f:json.dump(rows,f,indent=2);f.write('\n')
    print(sha(dst.read_bytes()),flush=True)
