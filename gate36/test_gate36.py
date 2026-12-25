"""Run from the repository root after building score and checks."""
import tempfile,unittest,subprocess,struct
from precision import *

class Gate36(unittest.TestCase):
    def test_published(self):
        data=evaluate()
        self.assertTrue(compare(data,read(H/'summary.json')))
        self.assertEqual(data['decision'],'ADVANCE_TO_CODEC_TRIAL')
        self.assertEqual(data['primary_byte_target'],12788863)
        self.assertEqual(data['primary']['v33'],B)
        self.assertEqual(total(sources(),'mp3'),28601795)
        self.assertEqual(data['primary']['n']+data['secondary']['n'],18)
        self.assertLess(data['max_error'],1e-6)
    def test_negative_records(self):
        z=read(H/'observed.json')[0]
        o=sources()[0]
        for key,v in [('input',''),('cmp',1),('archive',''),('bits',1),('steps',2),('different_bytes',1)]:
            bad=dict(z);bad[key]=v
            with self.assertRaises(ValueError):validate(o,bad)
        raw=csvread(H/'scores.csv')[:32]
        for key,v in [('symbols','-3'),('contexts','200'),('causal','nan'),('upper','-2'),('name','bad'),('bits','0'),('field','0')]:
            a=list(raw)
            a[0]=dict(a[0])
            a[0][key]=v
            with self.assertRaises(ValueError):normalize(a,o,z)
    def test_sizes(self):
        def rec(field=1,y=3,n=4,ch=1,cost=2.):
            return struct.pack('<d12H',cost,field,y,n,ch,*([0]*8))
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'test.trace'
            def run(b):
                p.write_bytes(b)
                return subprocess.run([H/'build/score',p],capture_output=True)
            self.assertEqual(run(rec()).returncode,0)
            for x in (b'',rec()[:-1],rec(field=0),rec(field=33),rec(y=4),rec(n=290),rec(ch=16),rec(cost=float('inf')),rec(cost=-.5)):
                self.assertNotEqual(run(x).returncode,0)
    def test_integrity(self):
        subprocess.run([H/'build/checks'],check=True)
    def test_sensitivity(self):
        data=read(H/'summary.json')
        hist=read(H/'alphabets.json')
        self.assertEqual(set(hist),{o['id']for o in sources()})
        for group in ('primary','secondary'):
            m=data[group]
            count=Counter()
            for r in m['files']:count.update(hist[r['id']])
            self.assertEqual(sum(count.values()),m['totals']['symbols'])
            self.assertLess(m['net_hold_tags'],m['hurdle'])
            self.assertTrue(all(row['passes']for row in m['leave_one_out']))
            self.assertGreater(estimate(m,count)['margin_after_q16'],0)
    def test_decision_paths(self):
        m=dict(pass_net=True,upper_free=T+1)
        self.assertEqual(decision(m,m),'ADVANCE_TO_CODEC_TRIAL')
        self.assertEqual(decision(m,dict(pass_net=False)),'NOT_ESTABLISHED')
        self.assertEqual(decision(dict(pass_net=False,upper_free=T-1),m),'STOP_FAMILY')
if __name__=='__main__':unittest.main(verbosity=2)
