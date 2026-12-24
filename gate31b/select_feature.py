from experiment import *
def choose(src):
    rows=[read(src/(k+'.CTD.json')) for k in OLD]
    gain={}
    for key in FAM:
        a=[x['probes'][key] for x in rows]
        u=sum(x['plain_bits'] for x in a);v=sum(x['feature_bits'] for x in a)
        gain[key]=dict(events=sum(x['events'] for x in a),plain_bits=u,feature_bits=v,
            incremental_bits=v-u,wins_over_plain=sum(x['feature_bits']>x['plain_bits'] for x in a))
    return dict(choice=max(FAM,key=lambda k:gain[k]['incremental_bits']),summary=gain)
if __name__=='__main__':
    src=Path(sys.argv[1])
    r=choose(src)
    with (src/'choice.json').open('x') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(r,indent=2))
