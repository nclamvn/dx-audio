"""Evidence and corruption tests. No music required."""
from pathlib import Path
import copy,hashlib,json,os,subprocess,tempfile,unittest
from unittest.mock import patch
import audit,codec32
class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev=audit.stages()
    def test_evidence(self):
        s,rows=audit.inspect(self.ev)
        self.assertEqual(s,audit.load(audit.HERE/'summary.json'))
        self.assertEqual(audit.csv_text(rows),(audit.HERE/'tracks.csv').read_text())
    def test_holdout_digest(self):
        self.assertEqual(hashlib.sha256((audit.HERE/'holdout.json').read_bytes()).hexdigest(),audit.DIGEST)
    def test_history_intersection(self):
        e=copy.deepcopy(self.ev)
        e['holdout'][1]['author']=e['holdout'][0]['author'].swapcase()
        with self.assertRaises(ValueError):audit.file_rows(e)
    def test_partial_panel(self):
        e=copy.deepcopy(self.ev);e['reference'].pop()
        with self.assertRaises(ValueError):audit.file_rows(e)
    def test_corrupt_entry(self):
        for f in ['cmp','different_bytes','length','restored']:
            e=copy.deepcopy(self.ev);e['paired'][2]['V32'][f]=1
            with self.assertRaises(ValueError):audit.file_rows(e)
    def test_illegal_direction(self):
        e=copy.deepcopy(self.ev);e['paired'][0]['order'].reverse()
        with self.assertRaises(ValueError):audit.file_rows(e)
    def test_forecast_tampering(self):
        e=copy.deepcopy(self.ev);e['forecast'][2]['forecast']['predicted_bytes']+=1
        with self.assertRaises(ValueError):audit.file_rows(e)
    def test_damage(self):
        # Isolate the Python wrapper so no corrupt native data is passed to a decoder.
        b=b'sample data'
        with patch.object(codec32,'native',return_value=b'DZpayload'):
            z=codec32.encode(b)
        with patch.object(codec32,'native',return_value=b):
            self.assertEqual(codec32.decode(z),b)
            for i in range(len(z)):
                q=bytearray(z);q[i]^=1
                with self.assertRaises(ValueError):codec32.decode(bytes(q))
            for i in (0,3,77,78,len(z)-1):
                with self.assertRaises(ValueError):codec32.decode(z[:i])
            with self.assertRaises(ValueError):codec32.decode(z+b'x')
    def test_bad_profile(self):
        for x in (-1,4,8,36,127):
            with self.assertRaises(ValueError):codec32.native(b'',x)
    def test_properties(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'keys'
            subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O2',str(audit.HERE/'invariants.cpp'),'-o',str(path)],check=True)
            r=json.loads(subprocess.check_output([str(path)],env=dict(os.environ,DX32_MODE='6')))
            self.assertEqual(r,self.ev['properties'])
    def test_integer_gate_and_timer(self):
        rows=audit.file_rows(self.ev)
        for r in rows:
            r.update(V2=100000,E=98000,V32=97000,ceiling=98000,abs_error_pp=.02,
                     encode_cpu_ratio=3,decode_cpu_ratio=3)
        self.assertEqual(audit.decision(rows)['status'],'PASS')
        rows[0]['V32']+=1
        self.assertFalse(audit.decision(rows)['checks']['3pct'])
        for r in rows:r.update(decode_cpu_ratio=3.0001)
        self.assertFalse(audit.decision(rows)['checks']['decode'])
if __name__=='__main__':unittest.main()
