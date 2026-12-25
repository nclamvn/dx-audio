"""Score every field with frozen parameters. Process the panels in order."""
from concurrent.futures import ThreadPoolExecutor
from observe import *
import io

def score(job):
    tr,o,z=job
    k=o['id']
    validate(o,z)
    p=tr/(k+'.trace')
    check(digest(p)==z['trace'],k)
    res=subprocess.run([H/'build/score',p],capture_output=True,text=True)
    check(res.returncode==0,(k,res.stderr))
    a=[]
    for j,r in enumerate(csv.DictReader(io.StringIO(res.stdout)),1):
        ref=z['fields'][names[j]]
        check(int(r['field'])==j and int(r['symbols'])==ref['symbols']and abs(float(r['bits'])-ref['bits'])<.01,(k,j))
        a.append(dict(id=k,name=names[j],**r))
    check(len(a)==32,k)
    print(k,'OK',flush=True)
    return a

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('traces',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    a=cli.parse_args()
    jobs=[(a.traces,o,read(a.traces/(o['id']+'.json')))for o in sources()]
    with ThreadPoolExecutor(a.jobs)as pool,a.out.open('x')as f:
        wr=None
        for chunk in [jobs[:10],jobs[10:]]:
            for rows in pool.map(score,chunk):
                if not wr:
                    wr=csv.DictWriter(f,rows[0].keys(),lineterminator='\n')
                    wr.writeheader()
                wr.writerows(rows)
                f.flush()
