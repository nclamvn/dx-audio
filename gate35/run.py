"""Score the primary panel first. Do not tune on the transfer panel."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse,csv,hashlib,io,math,subprocess
from observe import H,read,check,records

def charge(o):
    return 128+math.ceil(10+o['scale_sum']/((2**29-o['peak'])*math.log(2)))

def one(job):
    d,o=job
    k=o['id']
    p=d/(k+'.trace')
    with p.open('rb')as f:check(hashlib.file_digest(f,'sha256').hexdigest()==o['trace'],k)
    result=subprocess.check_output([H/'build/score',p],text=True)
    rows=[dict(id=k,**r)for r in csv.DictReader(io.StringIO(result))]
    check([int(r['width'])for r in rows]==[4,8,16,32],k)
    for r in rows:
        check((int(r['lines']),int(r['coeff']),int(r['events']))==
            (o['granule_channels'],o['coefficients'],o['events']),k)
        check(abs(float(r['bits'])-o['bits'])<.01,k)
    print(k,'checked',flush=True)
    return rows

def winner(rows,obs):
    return max([4,8,16,32],key=lambda w:sum(float(r['causal'])-charge(o)for rr,o in zip(rows,obs,strict=True)for r in rr if int(r['width'])==w))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('traces',type=Path)
    parser.add_argument('scores',type=Path)
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    obs=read(args.traces/'observed.json')
    check([r['id']for r in obs]==[r['id']for r,_ in records()],'order')
    with ProcessPoolExecutor(args.jobs)as pool, args.scores.open('x')as out:
        for i,j in [(0,10),(10,18)]:
            rr=list(pool.map(one,[(args.traces,r)for r in obs[i:j]]))
            if not i:
                writer=csv.DictWriter(out,rr[0][0].keys(),lineterminator='\n')
                writer.writeheader()
                print('primary width',winner(rr,obs[:10]),flush=True)
            for rows in rr:writer.writerows(rows)
            out.flush()
