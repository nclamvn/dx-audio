"""Recreate frozen DX33 archives and compare bytes with the supplied bundle."""
from concurrent.futures import ThreadPoolExecutor
from observe import *
def reproduce(args):
    d,o=args
    k=o['id']
    p=d/('transfer'if k.startswith('new-')else 'primary')/(k+'.mp3')
    b=p.read_bytes()
    ref=d/'archives'/(k+'.dx33')
    expected=ref.read_bytes()
    check(len(b)==o['mp3'] and sha(b)==o['input']and sha(expected)==o['archive'],k)
    a=v.encode(b,44)
    check(a==expected and len(a)==o['v33'],k)
    subprocess.run(['cmp',ref,'-'],input=a,check=True)
    return k
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('data',type=Path)
    cli.add_argument('--jobs',type=int,default=2)
    args=cli.parse_args()
    with ThreadPoolExecutor(args.jobs)as pool:
        for k in pool.map(reproduce,[(args.data,r)for r in sources()]):print(k,'DX33 profile 44 identical',flush=True)
