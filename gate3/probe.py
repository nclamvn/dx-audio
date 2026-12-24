"""Preflight a trusted MPEG-1 Layer III file with the frozen DXV2 probability model."""
from pathlib import Path
import os, sys, subprocess, argparse, hashlib, time, json, math

HERE = Path(__file__).resolve().parent
LABELS = ['tags','side','scalefactors','bounds','magnitudes','small_values',
          'signs','extensions','reservoir_aux','termination']
Q = 1 << 29

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_log(s):
    gate = [l.split()[1:] for l in s.splitlines() if l.startswith('GATE ')]
    rows = [l.split()[1:] for l in s.splitlines() if l.startswith('METER ')]
    if len(gate)!=1 or len(rows)!=10:
        raise ValueError('Unsupported or damaged input. '+s[-300:])
    return list(map(int,gate[0])),rows

def measure(data,mode):
    exe=HERE/'build'/'probe'
    t=time.perf_counter()
    r=subprocess.run([str(exe),'-np','-'],input=data,capture_output=True,
                     env=dict(os.environ,DX_PROBE=mode),timeout=900)
    elapsed=time.perf_counter()-t
    log=r.stderr.decode(errors='replace')
    if r.returncode: raise ValueError(log[-420:])
    g,rows=read_log(log)
    if mode!='audit' and (r.stdout or any(int(x[1]) for x in rows)):
        raise RuntimeError('Prediction must not emit coded bytes or bits')
    return g, rows, r.stdout, round(elapsed,5)

def raw_estimate(g,rows):
    frames,total,used,peak,prefix=g
    if not used and total:raise ValueError('No usable spectral sample. Try score mode.')
    # Side streams are fully scored. Only spectral costs need extrapolation.
    factor=total/used if used else 1
    return prefix+76+sum(float(row[4])*(factor if 4<=i<=7 else 1)
                         for i,row in enumerate(rows))/8

def predict(data,mode='fast'):
    if mode not in ('fast','score'):raise ValueError(mode)
    g,r,_,elapsed=measure(data,mode)
    n=len(data)
    frames,total,used,peak,prefix=g
    est=raw_estimate(g,r)
    info=dict(mode=mode,input_bytes=n,sha256=sha(data),frames=frames,
              fraction=round(used/total if total else 1,7),elapsed_s=elapsed)
    if mode=='fast':
        params=json.loads((HERE/'calibration.json').read_text())
        pred=max(76+prefix,round(est-params['bias_pp']*n/100))
        rad=math.ceil(params['radius_pp']*n/100)
        info.update(empirical_low_bytes=max(0,pred-rad),empirical_high_bytes=pred+rad,
                    uncorrected_bytes=round(est))
    else:
        # Renormalization and quantization allowance for this specific 31-bit coder.
        slack=sum(int(x[3]) for x in r)/((Q-peak)*math.log(2))
        pred=round(est+slack/8*.20)
        info.update(model_bits=round(sum(float(x[4]) for x in r),5),
             scale_allowance_bits=round(slack,4),
             v2_ceiling_bytes=math.ceil(est+(slack+10)/8))
    info.update(predicted_bytes=pred,predicted_reduction_pct=round(100-100*pred/n,6))
    for target in (35,40):
        limit=n*(100-target)//100
        if mode=='fast':
            decision='uncertain'
            if pred+rad<=limit:decision='likely'
            elif pred-rad>limit:decision='unlikely'
        else:
            decision='within_budget' if info['v2_ceiling_bytes']<=limit else 'not_certified'
        info['target_'+str(target)]=decision
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--mode',choices=['fast','score'],default='fast')
    a=p.parse_args()
    if not (HERE/'build'/'probe').is_file():
        subprocess.run([sys.executable,str(HERE/'build.py')],check=True)
    print(json.dumps(predict(a.file.read_bytes(),a.mode),indent=2))
