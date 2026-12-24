"""Summarize locked model-only traces. The channel-zero mode flag is pooled in packMP3."""
from pathlib import Path
import json,argparse,csv,io
from collections import defaultdict
from inputs import HERE,need,panel
from audit import read,verify_forecast

def canonical(tag):
    mode,channel,event=tag.split('_')
    need(channel in ('0','1') and mode in ('lr','ms'),'channel label')
    need(event in ('nz','mag','sign','escape'),'decision label')
    if channel=='0':
        need(mode=='lr','unexpected first-channel tag in frozen logs')
        return 'pooled_0_'+event
    return tag

def table(forecasts):
    p=panel()
    stats=defaultdict(lambda: [0,0.0])
    output=io.StringIO()
    w=csv.writer(output,lineterminator='\n')
    w.writerow(['id','mode','channel','decision','events','ideal_bits','bits_per_decision'])
    for r,v in zip(p,forecasts,strict=True):
        m=v['budget']
        verify_forecast(m,r)
        labels={canonical(tag):val for tag,val in m['ledger'].items()}
        need({t.split('_')[0]for t in labels if '_1_' in t}==set(r['modes']),'ch1 coverage')
        for tag,val in sorted(labels.items()):
            n,b=val['events'],val['bits']
            w.writerow([r['id'],*tag.split('_'),n,round(b,6),round(b/n,9)])
            stats[tag][0]+=n
            stats[tag][1]+=b
    for tag,(n,b) in sorted(stats.items()):
        w.writerow(['ALL',*tag.split('_'),n,round(b,6),round(b/n,9)])
    return output.getvalue()

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    a=cli.parse_args()
    text=table(read(HERE/'forecast.json'))
    path=HERE/'decisions.csv'
    if a.write:path.write_text(text)
    else:need(path.read_text()==text,'ledger')
    print(text[text.index('ALL,'):],end='')
