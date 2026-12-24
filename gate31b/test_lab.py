import copy,subprocess,unittest
from report import *
class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e,cls.w=reload(HERE)
    def test_recompute(self):
        rows,extra,s=score(self.e,self.w)
        self.assertEqual(s,read(HERE/'summary.json'))
        self.assertEqual(s['verified_replays'],28)
        self.assertEqual(s['verified_decodes'],45)
        self.assertEqual(s['primary_status'],'INCOMPLETE')
    def test_key_properties(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            test=Path(d)/'invariants'
            subprocess.run([os.getenv('CXX','c++'),'-O2','-std=c++17',str(HERE/'invariants.cpp'),'-o',str(test)],check=True)
            self.assertEqual(json.loads(subprocess.check_output([str(test)])),read(HERE/'properties.json'))
    def test_wrong_length(self):
        fake=copy.deepcopy(self.e)
        fake['old']['insurgent']['CTD']['size']+=1
        with self.assertRaises(ValueError):score(fake,self.w)
    def test_wrong_window(self):
        w=copy.deepcopy(self.w);w[1]['magnitudes']+=1
        with self.assertRaises(ValueError):score(self.e,w)
    def test_recovery_failure(self):
        fake=copy.deepcopy(self.e)
        fake['extra']['B']['pynchon']['candidate']['diff']=1
        with self.assertRaises(ValueError):score(fake,self.w)
    def test_bad_header(self):
        a=wrap(b'input',b'DZtest','candidate',3)
        for i in [0,4,5,22+24,79,81]:
            bad=bytearray(a);bad[i]^=1
            with self.assertRaises(ValueError):unpack(bytes(bad))
    def test_rank(self):
        self.assertAlmostEqual(rho([1,2,3,3],[7,5,4,4]),-1)
        self.assertIsNone(rho([1,1,1],[1,2,3]))
if __name__=='__main__':unittest.main()
