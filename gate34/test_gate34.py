"""Offline regression tests, including integrity failure paths and gate boundaries."""
import copy,hashlib,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import audit,codec34,inputs,trial,costs

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=inputs.panel()
        cls.d=audit.evidence()

    def test_reproduce(self):
        q,rs=audit.assess(self.d)
        self.assertEqual(q,audit.read(audit.HERE/'summary.json'))
        self.assertEqual(audit.csv_table(rs),(audit.HERE/'tracks.csv').read_text())

    def test_thresholds(self):
        s=audit.totals(audit.rows(self.d))
        s.update(V34=9700,V2=10000,max_pp=.02)
        for k in ('encode_cpu','decode_cpu'):s['time'][k]['median']=3
        self.assertTrue(all(audit.verdict(s).values()))
        s['V34']+=1
        self.assertFalse(audit.verdict(s)['size'])
        for k in ('encode','decode'):
            s['time'][k+'_cpu']['median']=3.000001
            self.assertFalse(audit.verdict(s)[k])
        s['max_pp']+=1e-6
        self.assertFalse(audit.verdict(s)['forecast'])

    def test_order_and_affinity(self):
        for key,val in [('order',['V34','V2']),('affinity',[7,8])]:
            d=copy.deepcopy(self.d)
            d['paired'][0][key]=val
            with self.assertRaises(ValueError):audit.rows(d)

    def test_invalid_time(self):
        for value in (0,float('nan'),float('inf'),-1):
            d=copy.deepcopy(self.d)
            d['paired'][0]['V34']['encode']['cpu']=value
            with self.assertRaises(ValueError):audit.rows(d)

    def test_all_profiles_checked(self):
        for k in audit.ORDER:
            s='paired' if k in ('V2','V34') else k
            for key in ('restored','different_bytes','cmp','length'):
                d=copy.deepcopy(self.d)
                d[s][1][k][key]=None
                with self.assertRaises(ValueError):audit.rows(d)

    def test_omission(self):
        for stage in audit.STAGES:
            d=copy.deepcopy(self.d)
            d[stage].pop()
            with self.assertRaises(ValueError):audit.rows(d)

    def test_forecast(self):
        for key in ('predicted_bytes','ceiling_bytes','mask','input_bytes','sha256'):
            m=copy.deepcopy(self.d['forecast'][0]['budget'])
            m[key]=-1
            with self.assertRaises(ValueError):audit.verify_forecast(m,self.p[0])

    def test_mode(self):
        r=self.p[0]
        m=copy.deepcopy(self.d['forecast'][0]['budget'])
        m['ledger']={k:v for k,v in m['ledger'].items()if k.startswith('ms')}
        with self.assertRaises(ValueError):audit.verify_forecast(m,r)

    def test_mode_parser(self):
        data=b''.join(bytes([255,251,144,h])+bytes(413)for h in (0,64,96,192))
        self.assertEqual(inputs.frames(data)['modes'],{'lr':2,'ms':1,'mono':1})
        with self.assertRaises(ValueError):inputs.frames(data[:-1])

    def test_cost_labels(self):
        result=costs.table(self.d['forecast'])
        self.assertEqual((audit.HERE/'decisions.csv').read_text(),result)
        self.assertEqual(costs.canonical('lr_0_sign'),'pooled_0_sign')
        self.assertNotIn(',lr,0,',result)
        self.assertNotIn(',ms,0,',result)
        self.assertIn(',ms,1,',result)
        with self.assertRaises(ValueError):costs.canonical('ms_0_mag')

    def test_profiles(self):
        self.assertEqual(trial.modes(),{'V34':11,'noPair':2,'noSplit':9,'neither':0})
        for k in [-1,8,10,16,44,255]:
            with self.assertRaises(ValueError):codec34.native(b'',k)

    def test_headers(self):
        raw=b'original'
        with patch.object(codec34,'native',return_value=b'DZstream'):
            z=codec34.encode(raw)
        with patch.object(codec34,'native',return_value=raw):
            self.assertEqual(codec34.decode(z),raw)
            for i in range(len(z)):
                broken=bytearray(z)
                broken[i]^=1
                with self.assertRaises(ValueError):codec34.decode(bytes(broken))
            for k in (0,1,77,78,len(z)-1):
                with self.assertRaises(ValueError):codec34.decode(z[:k])
            with self.assertRaises(ValueError):codec34.decode(z+b'0')
        with patch.object(codec34,'native',return_value=raw[:-1]):
            with self.assertRaises(ValueError):codec34.decode(z)

    def test_archive_hash(self):
        with tempfile.TemporaryDirectory() as f:
            path=Path(f)/'temporary'
            path.write_bytes(b'DX34'+bytes(100))
            obj=dict(bytes=104,archive=inputs.digest(path.read_bytes()))
            with self.assertRaises(ValueError):audit.archive_file(path,'V34',obj,self.p[0])

    def test_model_properties(self):
        with tempfile.TemporaryDirectory() as f:
            path=Path(f)/'properties'
            subprocess.run([os.getenv('CXX','c++'),'-O2','-std=c++17',str(audit.HERE/'properties.cpp'),'-o',path],check=True)
            y=subprocess.check_output([path],env=dict(os.environ,DX32_MODE='6',DX34_MODE='11'))
            self.assertEqual(y.strip(),b'gram=100000 causal=576')

    def test_disabled_legacy(self):
        dev=audit.validate_dev()
        self.assertLess(dev['11'],dev['3'])
        self.assertLess(dev['11'],dev['15'])

    def test_left_right_split(self):
        for i,r in enumerate(self.p):
            if not r['modes'].get('ms'):
                self.assertEqual(self.d['paired'][i]['V34']['bytes'],self.d['noSplit'][i]['noSplit']['bytes'])
                self.assertEqual(self.d['neither'][i]['neither']['bytes'],self.d['noPair'][i]['noPair']['bytes'])

if __name__=='__main__':unittest.main()
