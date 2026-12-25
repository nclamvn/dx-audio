"""Regression and negative tests. Build the C++ scorer first."""
import csv,json,math,struct,tempfile,unittest,subprocess
from audit import H,read,match,evaluate,check,charge,T,B
from pathlib import Path

class Test35(unittest.TestCase):
    def test_hurdles(self):
        s=read(H/'summary.json')
        self.assertEqual(s['threshold'],T)
        self.assertEqual(s['target_bytes']+T//8,B)
        self.assertEqual((B-s['three_pct_bytes'])*8,1012440)
        self.assertEqual((12920544-s['three_pct_bytes'])*8,T)
        self.assertEqual(s['decision'],'STOP_FAMILY')
        self.assertTrue(match(s,evaluate(H/'observed.json',H/'scores.csv')))

    def test_leave_one_out(self):
        for key in ('primary','transfer'):
            s=read(H/'summary.json')[key]
            self.assertLess(s['optimistic_plus_free'],s['threshold'])
            for r in s['files']:
                self.assertLess((s['optimistic']-r['upper'])*B,(s['v33']-r['v33'])*T)
                self.assertLess((s['net']-r['net'])*B,(s['v33']-r['v33'])*T)

    def test_bad_inputs(self):
        obs=read(H/'observed.json')
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'bad'
            for k,v in [('cmp',1),('different_bytes',1),('v33',10),('input',''),('trace','')]:
                original=obs[0][k]
                obs[0][k]=v
                path.write_text(json.dumps(obs))
                with self.assertRaises(ValueError):evaluate(path,H/'scores.csv')
                obs[0][k]=original
            with (H/'scores.csv').open()as f:rows=list(csv.DictReader(f))
            for k,v in [('bits','nan'),('id','other'),('hits','-1'),('causal','1000000'),('upper','-10'),('coeff','0')]:
                original=rows[1][k]
                rows[1][k]=v
                with path.open('w')as f:
                    w=csv.DictWriter(f,rows[0].keys())
                    w.writeheader()
                    w.writerows(rows)
                with self.assertRaises(ValueError):evaluate(H/'observed.json',path)
                rows[1][k]=original

    def test_trace_reader(self):
        tok=lambda *a:struct.pack('<BBH',*a)
        hdr=tok(255,1,578)
        start=tok(254,32,577)
        val=tok(0,0,32768)
        blob=hdr+start+val
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'tiny.trace'
            def run(b):
                p.write_bytes(b)
                return subprocess.run([H/'build/score',p],capture_output=True)
            r=run(blob)
            self.assertEqual(r.returncode,0)
            self.assertEqual(len(r.stdout.splitlines()),5)
            for bad in (b'',blob[:-1],blob[4:],hdr+start,hdr+start+tok(0,1,1234),
                        hdr+start+tok(0,0,0),blob+start+val,
                        tok(255,2,579)+start+val,hdr+tok(254,32,578)+val,hdr+start+tok(0,2,1)):
                self.assertNotEqual(run(bad).returncode,0)

    def test_online(self):
        with (H/'replay.csv').open()as f:rows=list(csv.DictReader(f))
        with (H/'scores.csv').open()as f:base=[r for r in csv.DictReader(f)if r['width']=='32']
        self.assertEqual(len(rows),18)
        for x,y in zip(rows,base,strict=True):
            self.assertEqual((x['id'],x['groups']),(y['id'],y['groups']))
            err=abs(float(x['online_bits'])-float(y['causal']))
            self.assertLess(err,.001)
            self.assertAlmostEqual(err,float(x['abs_error_bits']),places=12)
if __name__=='__main__':unittest.main(verbosity=2)
