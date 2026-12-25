"""Verify the 18 paired MP3 and DX33 files in the local CC0 bundle."""
import sys,argparse,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from observe import records,read,check,sha,H,v33
sys.path.insert(0,str(H.parent/'gate34'))
import inputs

def selection(tree):
    check(sha(tree.read_bytes())=='f65c818987c74763d1837abf7f775073d72bfa9301bb6851fdf65c6c05a905ea','tree hash')
    t=read(tree)
    check(t['sha']==inputs.REV,'snapshot')
    check(sha((H/'transfer.json').read_bytes())=='c62beaf96ef419e61e1dc03eb5fc5cad0da4bf35ed19179ce27f96cb885084cd','transfer manifest')
    paths=[]
    for r in inputs.panel():
        files=[v for v in t['tree']if v['path'].endswith('.mp3')and v['size']>=500000 and v['path'].split('/')[0].lower()==r['id']]
        files.sort(key=lambda v:(max(0,v['size']-2000000),sha(('DX34/'+v['path']).encode())))
        check(files[0]['path']==r['path'],'primary')
        if files[1]['size']<=2000000:paths.append(files[1]['path'])
    second=read(H/'transfer.json')
    check(paths==[r['path']for r in second],'rank-1 selection')
    old={s['sha256']for name in inputs.PREVIOUS for s in read(H.parent/name)}
    check(not old.intersection(r['sha256']for r in second),'prior panel overlap')
    return {v['path']:v['sha']for v in t['tree']}

def reject(a):
    damaged=[a[:77],a[:-1],a+b'0']
    for idx in (0,4,5,78,len(a)//2,len(a)-1):
        x=bytearray(a)
        x[idx]^=1
        damaged.append(bytes(x))
    for z in damaged:
        try:v33.decode(z)
        except ValueError:continue
        raise ValueError('damaged stream accepted')
    return len(damaged)

def job(t):
    d,item,ref,o,blobs,full=t
    k=item['id']
    p=d/('primary'if ref else 'transfer')/(k+'.mp3')
    a=(d/'archives'/(k+'.dx33')).read_bytes()
    b=p.read_bytes()
    check(k==o['id']and len(b)==item['bytes']==o['mp3']and sha(b)==item['sha256']==o['input'],k)
    check(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blobs[item['path']],k)
    check(len(a)==o['v33']and sha(a)==o['archive']and a[:6]==b'DX33\x01,',k)
    if ref:check(sha(a)==ref['archive'],k)
    n=reject(a)
    if full:
        recovered=v33.decode(a)
        check(recovered==b and sha(recovered)==o['restored'],k)
        subprocess.run(['cmp',p,'-'],input=recovered,check=True)
    return k,n

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    cli.add_argument('--skip-decode',action='store_true',help='check hashes and corruptions only')
    a=cli.parse_args()
    blobs=selection(a.folder/'tree.json')
    obs=read(H/'observed.json')
    jobs=[(a.folder,r,ref,o,blobs,not a.skip_decode)for (r,ref),o in zip(records(),obs,strict=True)]
    with ThreadPoolExecutor(a.jobs)as pool:
        for k,n in pool.map(job,jobs):print(k,'hashes OK, rejected',n,'damaged archives',''if a.skip_decode else 'cmp OK',flush=True)
