"""Verify a local DX-Audio V3.4 sample bundle. Build gate34 first."""
from pathlib import Path
import argparse,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
import audit,inputs,codec34

def check_broken(blob):
    tested=0
    for pos in [0,4,5,78,len(blob)//2,len(blob)-1]:
        candidate=bytearray(blob)
        candidate[pos]^=1
        try:
            codec34.decode(bytes(candidate))
        except ValueError:
            tested+=1
        else:raise ValueError(('corruption accepted',pos))
    for candidate in [blob[:77],blob[:-1],blob+b'0']:
        try:
            codec34.decode(candidate)
        except ValueError:
            tested+=1
        else:raise ValueError('truncation or append accepted')
    return tested

def verify(job):
    directory,item,pair=job
    k=item['id']
    inputs.need(item['id']==pair['id'],'file alignment')
    source=directory/'fresh'/(k+'.mp3')
    b=source.read_bytes()
    inputs.need(len(b)==item['bytes'] and inputs.digest(b)==item['sha256'],k)
    z=audit.archive_file(directory/'primary'/(k+'.dx34'),'V34',pair['V34'],item)
    count=check_broken(z)
    raw=codec34.decode(z)
    inputs.need(raw==b and inputs.digest(raw)==item['sha256'],'mismatch')
    subprocess.run(['cmp',source,'-'],input=raw,check=True)
    return k,count

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('bundle',type=Path)
    cli.add_argument('--jobs',type=int,choices=range(1,9),default=2)
    a=cli.parse_args()
    obs=audit.read(audit.HERE/'paired.json')
    jobs=[(a.bundle,r,p)for r,p in zip(inputs.panel(),obs,strict=True)]
    with ThreadPoolExecutor(a.jobs)as pool:
        for k,n in pool.map(verify,jobs):
            print(k,'0 differences, rejected',n,'damaged variants',flush=True)
