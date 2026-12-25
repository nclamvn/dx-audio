"""Replay masked-symbol forecasts and verify 576 independent posterior sums."""
from observe import *
B=H/'build'
def prepare():
    B.mkdir(exist_ok=True)
    s=(H/'model.hpp').read_text()
    s=s[:s.index('    array<double,2> cost(')]+'};\n'+s[s.index('inline int bucket('):]
    for a,b in [('template<bool train>','template<class Reveal>'),('const Path& p,int y)','const Path& p,Reveal reveal)'),('if(train){','{ int y=reveal();')]:
        check(s.count(a)==1,a)
        s=s.replace(a,b)
    (B/'blind.hpp').write_text(s)
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-ffp-contract=off','-I.', '-Ibuild','replay.cpp','-o','build/replay'],cwd=H,check=True)
def work(task):
    d,z,base=task
    k=z['id']
    p=d/(k+'.trace')
    check(digest(p)==z['trace'],k)
    rows=subprocess.check_output([B/'replay',p],text=True).splitlines()
    dif=[]
    score=0
    for j,(r,b) in enumerate(zip(rows,base,strict=True),1):
        i,t=r.split()
        check(int(i)==int(b['field'])==j and b['id']==k,k)
        dif.append(abs(float(t)-float(b['causal'])))
        score+=float(t)
    check(len(dif)==32 and max(dif)<.001,k)
    print(k,'replayed',flush=True)
    return [k,score,max(dif),sum(dif)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('traces',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    prepare()
    with (H/'scores.csv').open()as f:base=list(csv.DictReader(f))
    obs=read(H/'observed.json')
    jobs=[(a.traces,z,base[i*32:(i+1)*32])for i,z in enumerate(obs)]
    with ThreadPoolExecutor(a.jobs)as pool,a.out.open('x')as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['id','sequential_bits','max_abs_error','sum_abs_error'])
        for row in pool.map(work,jobs):writer.writerow(row);f.flush()
