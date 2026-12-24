"""Recompute the diagnostic gate. No audio or external dependencies for archived data."""
from experiment import *
import csv,math,statistics as st
from select_feature import choose
FIELDS=WIN[-4:]
def require(c,msg):
    if not c:raise ValueError(msg)
def ranks(x):
    a=sorted(x)
    return [a.index(v)+(a.count(v)-1)/2 for v in x]
def rho(x,y):
    if len(x)<3 or len(set(x))<2 or len(set(y))<2:return None
    a,b=ranks(x),ranks(y);u=st.mean(a);v=st.mean(b)
    return sum((s-u)*(t-v) for s,t in zip(a,b))/math.sqrt(sum((s-u)**2 for s in a)*sum((t-v)**2 for t in b))
def panels():
    return {p:read(HERE/('panel'+p+'.json')) for p in ('A','B')}
def collect(src):
    z={};w=[]
    for k in OLD:
        e={m:read(src/(k+'.'+m+'.json')) for m in ('V2','CTD','candidate')}
        if k in FOCUS:e['cut']=read(src/(k+'.cut.json'))
        a=e['V2'].pop('windows');b=e['CTD'].pop('windows')
        require(len(a)==len(b),k)
        for r,s in zip(a,b):
            require(all(r[h]==s[h] for h in ('i','blocks','short','ms','lines')),k)
            w.append(dict(id=k,**s,**{'v2_'+h:r[h] for h in FIELDS}))
        e['V2'].pop('probes');z[k]=e
    extra={p:{d['id']:{m:read(src/(d['id']+'.'+m+'.json')) for m in ('CTD','control','candidate')} for d in items}
           for p,items in panels().items()}
    require(choose(src)==read(HERE/'choice.json'),'choice')
    return dict(original=read(src/'original.json'),old=z,extra=extra),w
def save(f,d):
    with f.open('x') as s:json.dump(d,s,indent=1,ensure_ascii=False,allow_nan=False);s.write('\n')
def table(f,rows):
    with f.open('x',encoding='utf-8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({a:round(b,9) if isinstance(b,float) else b for a,b in r.items()})
def reload(folder):
    with (folder/'windows.csv').open() as f:
        w=[{k:v if k=='id' else int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    return read(folder/'evidence.json'),w
def check(r,d,m):
    require(r['id']==d['id'] and r['source']==d['sha256'] and r['method']==m and r['size']>0,d['id'])
    require(len(bytes.fromhex(r['archive']))==32,d['id'])
    require(r['profile']==dict(V2=0,CTD=0,cut=9,control=-3,candidate=3)[m],'profile')
    if 'bits' not in r:require(r['diff']==0 and r['restored']==d['sha256'],'different bytes')
def score(e,windows):
    rows=[]; refs={m:{r['id']:r for r in read(REF/(m+'.json'))} for m in ('CTD','V2')}
    require(set(e['old'])==set(e['original'])==set(OLD)=={w['id'] for w in windows},'track set')
    require(read(HERE/'properties.json')=={'P':2660,'R':87846,'E':4624},'key tests')
    for k,d in OLD.items():
        z=e['old'][k];a=z['V2'];b=z['CTD'];v=a['size'];n=d['bytes'];y=b['size']
        for m,r in z.items():check(r,d,m)
        w=[i for i in windows if i['id']==k]
        require([i['i'] for i in w]==list(range(len(w))),k)
        def total(field):return sum(row[field] for row in w)
        for m,prefix in [('V2','v2_'),('CTD','')]:
            r=z[m];ref=refs[m][k]
            require(ref['stored_bytes']==r['size'] and ref['archive_sha256']==r['archive'],k)
            require(sum(r['bits'].values())==r['size']*8 and min(r['bits'].values())>=0 and r['bits']['header']>=696,k)
            for raw,label in zip(FIELDS,KEYS[4:8]):require(total(prefix+raw)==r['bits'][label],k+label)
        raw=e['original'][k]
        keys=KEYS[4:8]
        require(raw['signs']==total('signs') and raw['other']+sum(raw[i] for i in keys)==8*n,k)
        require(total('signs')==b['probes']['P']['events'],k)
        g={i:12.5*(a['bits'][i]-b['bits'][i])/v for i in keys}
        x={i:12.5*(raw[i]-b['bits'][i])/n for i in keys}
        pp=100*(1-y/v);pct=100*(1-y/n)
        pairs=[]
        for t in w:
            vb=sum(t['v2_'+i] for i in FIELDS);cb=sum(t[i] for i in FIELDS)
            if t['blocks']==160 and t['signs']>=100 and vb:
                pairs.append((t['hit2']/(2*t['signs']),(vb-cb)/vb))
        def within(offset):
            return rho([a[0] for a in pairs],[b[1] for b in pairs[offset:]+pairs[:offset]])
        cut=z['cut']['size'] if k in FOCUS else None
        sh=sum(a['short'].values())-sum(b['short'].values())
        r=dict(id=k,title=d['title'],kbps=int(d['bit_rate'])/1000,mp3=n,V2=v,CTD=y,
            saved_mp3_pct=pct,gain_v2_pct=pp,bytes_vs_v2=v-y,
            mag_pp=g['magnitudes']+g['small'],sign_pp=g['signs'],extensions_pp=g['extensions'],rest_pp=pp-sum(g.values()),
            mag_vs_raw_pp=x['magnitudes']+x['small'],sign_vs_raw_pp=x['signs'],ext_vs_raw_pp=x['extensions'],rest_vs_raw_pp=pct-sum(x.values()),
            sign_hit_pct=50*total('hit2')/total('signs'),coverage_pct=100*total('active')/total('signs'),
            long_sign_hit_pct=50*total('longhit2')/total('longsign'),relative_error=total('err16')/(16*total('mag')),
            short_pct=100*total('short')/total('blocks'),ms_pct=100*total('ms')/total('blocks'),
            short_gain_pp=sh*12.5/v,windows=len(pairs),rho_within=within(0),rho_shift=within(len(pairs)//2),
            masked_bytes=cut,history_cost=cut-y if cut else None,history_pp=100*(cut-y)/v if cut else None,
            edge_archive=z['candidate']['size'],edge_saved=y-z['candidate']['size'],
            edge_ideal_bytes=b['probes']['E']['feature_bits']/8,edge_zero_pct=100*raw['last_zero']/raw['pairs'],
            prior_zero_pct=100*raw['prev_zero']/raw['pairs'])
        rows.append(r)
    fs=['sign_hit_pct','relative_error','kbps','short_pct','ms_pct','coverage_pct','saved_mp3_pct']
    def corr(rr,h):return rho([r[h] for r in rr],[r['gain_v2_pct'] for r in rr])
    def sumf(f):return sum(r[f] for r in rows)
    q={f:sum(a[f] for a in e['original'].values()) for f in next(iter(e['original'].values()))}
    s=dict(files=len(rows),windows=sumf('windows'),CTD=sumf('CTD'),V2=sumf('V2'),mp3=sumf('mp3'),
           rho={h:corr(rows,h) for h in fs},median_within=st.median(r['rho_within'] for r in rows),
           median_shift=st.median(r['rho_shift'] for r in rows),positive=sum(r['rho_within']>0 for r in rows),
           within_over_shift=sum(r['rho_within']>r['rho_shift'] for r in rows),
           edge_saved=sumf('edge_saved'),edge_wins=sum(r['edge_saved']>0 for r in rows),
           edge_total=sumf('edge_archive'),edge_gap=sumf('edge_archive')-sumf('V2')*97//100,
           pct_edge_vs_v2=100*(1-sumf('edge_archive')/sumf('V2')),source=q,
           costs={a:sum(r[a]*r['V2']/100 for r in rows) for a in ['mag_pp','sign_pp','extensions_pp','rest_pp']})
    s['loo_sign_range']= [min(corr([r for r in rows if r['id']!=k],'sign_hit_pct') for k in OLD),
                          max(corr([r for r in rows if r['id']!=k],'sign_hit_pct') for k in OLD)]
    s['rho_sign_no_focus']=corr([r for r in rows if r['id'] not in FOCUS],'sign_hit_pct')
    s['between_128']=corr([r for r in rows if r['kbps']==128],'sign_hit_pct')
    expected=read(HERE/'choice.json')
    for code,probe in expected['summary'].items():
        g=[z['CTD']['probes'][code] for z in e['old'].values()]
        for f in ('feature_bits','plain_bits','events'):require(abs(sum(r[f] for r in g)-probe[f])<1e-5,code)
        require(abs(probe['feature_bits']-probe['plain_bits']-probe['incremental_bits'])<1e-5,code)
    require(max(FAM,key=lambda x:expected['summary'][x]['incremental_bits'])==expected['choice']=='E','wrong choice')
    old=list(OLD.values())+read(REF.parent/'benchmark/tracks.json')+read(REF.parent/'gate3/holdout.json')
    fresh=[];s['panels']={}
    for p,docs in panels().items():
        data=e['extra'][p];require(set(data)=={r['id'] for r in docs} and len(data)==len(docs),p)
        for d in docs:
            k=d['id']
            require(not any(t['author'].casefold()==d['author'].casefold() or t['sha256']==d['sha256'] for t in old),k)
            require(d['license']=='CC0' and 300000<=d['bytes']<=1600000 and float(d['duration'])>=15 and int(d['sample_rate'])>=32000,k)
            old.append(d)
            for m,r in data[k].items():check(r,d,m)
            a,b,c=[data[k][m]['size'] for m in ['CTD','control','candidate']]
            fresh.append(dict(panel=p,id=k,title=d['title'],author=d['author'],mp3=d['bytes'],CTD=a,plain=b,E=c,vs_CTD=a-c,vs_plain=b-c,different_bytes=0))
        rr=[r for r in fresh if r['panel']==p]
        zz={f:sum(r[f] for r in rr) for f in ('mp3','CTD','plain','E','vs_CTD','vs_plain')}
        wins=sum(r['vs_CTD']>0 for r in rr)
        zz.update(n=len(rr),wins=wins,plain_wins=sum(r['vs_plain']>0 for r in rr),saving_pct=100*zz['vs_CTD']/zz['CTD'])
        zz['result']='INCOMPLETE' if len(rr)<4 else 'PASS' if min(zz['vs_CTD'],zz['vs_plain'])>0 and wins*2>len(rr) else 'NOT CONFIRMED'
        s['panels'][p]=zz
    s.update(verified_replays=2*len(rows),verified_decodes=len(FOCUS)+len(rows)+3*len(fresh),
             primary_status=s['panels']['A']['result'],supplement_status=s['panels']['B']['result'])
    return rows,fresh,s
if __name__=='__main__':
    if len(sys.argv)==3:
        out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
        e,w=collect(Path(sys.argv[1]))
        save(out/'evidence.json',e);table(out/'windows.csv',w)
        rows,fresh,s=score(*reload(out))
        save(out/'summary.json',s);table(out/'tracks.csv',rows);table(out/'validation.csv',fresh)
    else:
        rows,fresh,s=score(*reload(HERE))
        require(s==read(HERE/'summary.json'),'summary mismatch')
    print(json.dumps(s,indent=2))
