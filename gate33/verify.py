"""Check physical archives against published hashes without needing the development files."""
from pathlib import Path
import argparse
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor

import audit
import codec33

HEAD = {'V2': b'DXV2', 'V32': b'DX32\x01\x06',
        'V33': b'DX33\x01,', 'fixed': b'DX33\x01<'}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def stream(path, name, record):
    z = path.read_bytes()
    audit.check(z.startswith(HEAD[name]), ('header', path))
    audit.check(len(z) == record['bytes'] and digest(z) == record['archive'], ('hash', path))
    return z


def source(fresh, t):
    path = fresh / (t['id'] + '.mp3')
    b = path.read_bytes()
    audit.check(len(b) == t['bytes'] and digest(b) == t['sha256'], ('input', path))
    return path, b


def verify_primary(job):
    fresh, primary, t, record = job
    path, b = source(fresh, t)
    z = stream(primary / (t['id'] + '.dx33'), 'V33', record)
    restored = codec33.decode(z)
    audit.check(b == restored and digest(restored) == record['restored'], ('decode', path))
    subprocess.run(['cmp', str(path), '-'], input=restored, check=True)
    return t['id']


def verify_runs(path, ev):
    # Recovered lengths, equality records and time ratios are audited separately.
    audit.audit_replay(path, audit.here)
    count = 0
    for stage in ('paired', 'reference', 'forced'):
        for obs in ev[stage]:
            for name in obs['order']:
                stream(path / (obs['id'] + '.' + name + '.bin'), name, obs[name])
                count += 1
    audit.check(count == 112, 'incomplete run')
    print('Archive hashes matched:', count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fresh', type=Path)
    parser.add_argument('--primary', type=Path, help='decode all ten distributed archives')
    parser.add_argument('--runs', type=Path, help='check trial and baseline outputs')
    parser.add_argument('--jobs', type=int, choices=range(1, 9), default=2)
    a = parser.parse_args()
    ev = audit.evidence()
    audit.assess(ev)
    panel = audit.read(audit.here / 'panel.json')
    for t in panel:
        source(a.fresh, t)
    print('Input hashes matched:', len(panel))
    if a.runs:
        verify_runs(a.runs, ev)
    if a.primary:
        jobs = [(a.fresh, a.primary, t, r['V33']) for t, r in
                zip(panel, ev['paired'], strict=True) if t['primary']]
        with ThreadPoolExecutor(a.jobs) as pool:
            for k in pool.map(verify_primary, jobs):
                print(k, 'OK', flush=True)


if __name__ == '__main__':
    main()
