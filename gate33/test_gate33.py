"""Regression checks and negative tests, no music required."""
from pathlib import Path
import copy,hashlib,json,os,subprocess,tempfile,unittest
from unittest.mock import patch
import audit,codec33
class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel=audit.read(audit.here/'panel.json')
        cls.ev=audit.evidence()
    def test_recompute(self):
        s,rs=audit.assess(self.ev)
        self.assertEqual(s,audit.read(audit.here/'summary.json'))
        self.assertEqual(audit.table(rs),(audit.here/'tracks.csv').read_text())
    def test_panel(self):
        a=copy.deepcopy(self.panel)
        a[10]['primary']=True
        with self.assertRaises(ValueError):audit.verify_panel(a)
        a=copy.deepcopy(self.panel);a[-1]['source_sha256']=a[5]['source_sha256']
        with self.assertRaises(ValueError):audit.verify_panel(a)
    def test_integrity(self):
        for k in ('restored','different_bytes','length','cmp'):
            a=copy.deepcopy(self.ev)
            a['paired'][1]['V33'][k]=None
            with self.assertRaises(ValueError):audit.rows_for(self.panel,a)
    def test_mismatched_replay(self):
        a=copy.deepcopy(self.ev);a['baseline'][0]['archive']='0'*64
        with self.assertRaises(ValueError):audit.rows_for(self.panel,a)
    def test_missing_mode(self):
        a=copy.deepcopy(self.ev)
        a['forecast'][3]['forecast']['ledger']['sign']['fallback']+=1
        with self.assertRaises(ValueError):audit.rows_for(self.panel,a)
    def test_order(self):
        a=copy.deepcopy(self.ev)
        a['paired'][2]['order'].reverse()
        with self.assertRaises(ValueError):audit.rows_for(self.panel,a)
    def test_threshold(self):
        rows=audit.rows_for(self.panel,self.ev)
        for r in rows:
            r.update(V2=100000,V32=98000,V33=97000,encode_cpu_ratio=3,decode_cpu_ratio=3,ceiling=98000,error_pp=.02)
        self.assertTrue(all(audit.verdict(audit.summarize(rows[:10]),audit.summarize(rows)).values()))
        rows[1]['V33']+=1
        self.assertFalse(audit.verdict(audit.summarize(rows[:10]),audit.summarize(rows))['size'])
        for r in rows:r['encode_cpu_ratio']+=.0001
        self.assertFalse(audit.verdict(audit.summarize(rows[:10]),audit.summarize(rows))['encode'])
    def test_header_and_payload(self):
        # Isolate header checks from the native decoder.
        raw=b'sample';inner=b'DZtest'
        with patch.object(codec33,'native',return_value=inner):
            blob=codec33.encode(raw)
        with patch.object(codec33,'native',return_value=raw):
            self.assertEqual(codec33.decode(blob),raw)
            for i in range(len(blob)):
                a=bytearray(blob);a[i]^=1
                with self.assertRaises(ValueError):codec33.decode(bytes(a))
            for n in [0,4,77,78,len(blob)-1]:
                with self.assertRaises(ValueError):codec33.decode(blob[:n])
            with self.assertRaises(ValueError):codec33.decode(blob+b'0')
    def test_invalid_profile(self):
        for m in (0,6,-1,42,61,999):
            with self.assertRaises(ValueError):codec33.native(b'',m)
    def test_gate_math(self):
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/'props'
            subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O2',str(audit.here/'properties.cpp'),'-o',str(exe)],check=True)
            s=subprocess.check_output([str(exe)],env=dict(os.environ,DX32_MODE='6',DX33_MODE='44'))
            self.assertEqual(s.strip(),b'costs=65536 credits=262145')
    def test_supplement(self):
        from supplement import compute
        results=compute(audit.read(audit.here/'stereo.json'),self.ev,self.panel)
        self.assertEqual(results,audit.read(audit.here/'sensitivity.json'))
    def test_damaged_forced_report(self):
        a=copy.deepcopy(self.ev);a['forced'][0]['fixed']['bytes']+=12345
        with self.assertRaises(ValueError):audit.rows_for(self.panel,a)
if __name__=='__main__':unittest.main()
