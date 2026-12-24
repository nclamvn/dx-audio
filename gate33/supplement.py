"""Independent recalculation of the non-gating, post hoc stereo sensitivity table."""
import json,argparse,statistics
from audit import here,read,check,verified,gain,evidence
def compute(data,ev,panel):
    check(len(data)==6,'stereo panel')
    rows=[]
    for j,t in enumerate(x for x in panel if x.get('cell')=='L2'):
        s=data[j];k=t['source']
        check(k==s['source'] and s['id']==k+'-LR' and s['bytes']==t['bytes'],'matched input')
        check(s['sha256']!=t['sha256'] and set(s['modes']['LR'])=={'lr'},'joint flag')
        for key in ('V2','V32','V33'):verified(s[key],s)
        i=next(i for i,v in enumerate(panel)if v['id']==t['id'])
        n=next(i for i,v in enumerate(panel)if v['id']==k+'-S2')
        a,b,c=ev['paired'][i],ev['paired'][n],ev['reference'][i]
        v=s['V2']['bytes'];z=s['V33']['bytes']
        row=dict(source=k,V2_default=a['V2']['bytes'],V32_default=c['V32']['bytes'],V33_default=a['V33']['bytes'],
                 V2_lr=v,V32_lr=s['V32']['bytes'],V33_lr=z,V2_shine=b['V2']['bytes'],V33_shine=b['V33']['bytes'],
                 ms_flags=s['modes']['L2'].get('ms',0),frame_headers=sum(s['modes']['L2'].values()))
        row['default_pct']=gain(row['V2_default'],row['V33_default'])
        row['lr_pct']=gain(v,z)
        row['delta_pp']=row['lr_pct']-row['default_pct']
        row['delta_bytes']=z-row['V33_default']
        rows.append(row)
    out={}
    for cell in ('default','lr','shine'):
        v,z=[sum(r[key+'_'+cell]for r in rows)for key in ('V2','V33')]
        out[cell]=dict(V2=v,V33=z,gain_pct=gain(v,z))
    out.update(tracks=rows,positive=sum(r['delta_pp']>0 for r in rows),smaller=sum(r['delta_bytes']<0 for r in rows),
               mean_pp=statistics.mean(r['delta_pp']for r in rows),median_pp=statistics.median(r['delta_pp']for r in rows),
               total_delta=out['lr']['V33']-out['default']['V33'],verified_decodes=18)
    return out
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    res=compute(read(here/'stereo.json'),evidence(),read(here/'panel.json'))
    path=here/'sensitivity.json'
    if args.write:path.write_text(json.dumps(res,indent=2)+'\n')
    else:check(res==read(path),'sensitivity result mismatch')
    print(res['positive'],res['mean_pp'],res['total_delta'])
