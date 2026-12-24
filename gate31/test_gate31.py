"""No downloads needed. Run from repo root with unittest discover -s gate31."""
import json,unittest,copy,sys
from unittest.mock import patch
from pathlib import Path
from subprocess import CompletedProcess
import codec31
from report import audit,evaluate,inputs,HERE,read,MODES

class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs,cls.data=inputs(HERE)
    def test_evidence(self):
        rows,s=audit()
        self.assertEqual(s,read(HERE/'summary.json'))
        self.assertEqual(s['verified'],14*len(MODES))
        self.assertEqual(s['gate_pass'],s['forecast_pass'] and s['byte_pass'] and s['size_pass'])
        self.assertEqual(s['size_pass'],100*sum(r['CTD'] for r in rows)<=97*sum(r['V2'] for r in rows))
    def test_disjoint(self):
        old=read(HERE.parent/'gate3/holdout.json')+read(HERE.parent/'benchmark/tracks.json')
        self.assertFalse({r['sha256'] for r in self.docs.values()}&{r['sha256'] for r in old})
        self.assertFalse({r['author'].casefold() for r in self.docs.values()}&{r['author'].casefold() for r in old})
    def test_corrupted_records(self):
        k=next(iter(self.docs))
        for field,value in [('restored_sha256',''),('different_bytes',1),('restored_bytes',1)]:
            changed=copy.deepcopy(self.data)
            changed['T'][k][field]=value
            _,s=evaluate(self.docs,changed)
            self.assertFalse(s['byte_pass'])
            self.assertFalse(s['gate_pass'])
        changed=copy.deepcopy(self.data)
        changed['preflight'][k]['predicted_bytes']+=9
        with self.assertRaises(ValueError):evaluate(self.docs,changed)
        del changed['preflight'][k]
        with self.assertRaises(ValueError):evaluate(self.docs,changed)
    def test_decision_is_exact(self):
        data=copy.deepcopy(self.data)
        rows,_=evaluate(self.docs,data)
        limit=sum(r['V2'] for r in rows)*97//100
        k=rows[0]['id']
        for over in (0,1):
            data['CTD'][k]['stored_bytes']=limit+over-sum(r['CTD'] for r in rows[1:])
            self.assertEqual(evaluate(self.docs,data)[1]['size_pass'],not over)

class Format(unittest.TestCase):
    def test_envelope(self):
        x=b'mock input'
        with patch.object(codec31,'native',return_value=b'DZpayload'):
            blob=codec31.encode(x)
        self.assertEqual(len(blob),77+len(b'DZpayload'))
        with patch.object(codec31,'native',return_value=x):
            self.assertEqual(codec31.decode(blob),x)
            for i in [0,4,7,15,52,78,len(blob)-1]:
                y=bytearray(blob);y[i]^=1
                with self.assertRaises(ValueError):codec31.decode(bytes(y))
            for y in [blob[:3],blob[:-1],blob+b'x']:
                with self.assertRaises(ValueError):codec31.decode(y)
    def test_no_coded_bytes_in_estimate(self):
        p=CompletedProcess([],0,b'z',b'COST31 11 1 1 5.0\n')
        with patch.object(codec31.subprocess,'run',return_value=p):
            with self.assertRaises(ValueError):codec31.estimate(b'source')
    def test_reject_invalid_profile(self):
        with self.assertRaises(ValueError):codec31.native(b'input',0)
if __name__=='__main__':unittest.main()
