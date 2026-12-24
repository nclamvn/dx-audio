import unittest, tempfile, json, csv
from pathlib import Path
from report import evaluate, load, HERE
from unittest.mock import patch
import probe

class Gate(unittest.TestCase):
    def test_evidence(self):
        rows,s=evaluate()
        self.assertEqual(s,load('summary.json'))
        self.assertTrue(s['gate_pass'])
        self.assertEqual(s['integrity_pass'],11)
        self.assertEqual(sum(s['emitted_bits'].values()),s['archive_bytes']*8)
        for r in rows:
            for pct in (35,40):
                budget=r['input_bytes']*(100-pct)//100
                decision='likely' if r['high_bytes']<=budget else 'unlikely' if r['low_bytes']>budget else 'uncertain'
                self.assertEqual(r['fast_'+str(pct)],decision)
    def test_reference(self):
        with open(HERE.parent/'benchmark/results.csv') as f:
            original={r['id']:r for r in csv.DictReader(f) if r['method']=='V2'}
        ref=load('reference_ledger.json')
        self.assertEqual(set(original),{r['id'] for r in ref})
        for r in ref:
            self.assertEqual(sum(r['bits'].values())+r['header'],8*r['size'])
            self.assertEqual(int(original[r['id']]['stored_bytes']),r['size'])
    def test_reject_changed_forecast(self):
        with self.assertRaises(ValueError):evaluate(digest='0'*64)
    def test_reject_failure(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'changed.json'
            for key,value in [('different_bytes',1),('match_v2',False),('archive_bytes',1),('recovered_sha256','')]:
                data=load('actuals.json')
                data[0][key]=value
                f.write_text(json.dumps(data))
                self.assertFalse(evaluate(actuals=f)[1]['gate_pass'])
    def test_no_output(self):
        from subprocess import CompletedProcess
        log=b'GATE 1 1 1 1 11\n'+b'METER 0 0 0 0 0 0\n'*10
        for mode in ['fast','score']:
            with patch.object(probe.subprocess,'run',return_value=CompletedProcess([],0,b'x',log)):
                with self.assertRaises(RuntimeError):probe.measure(b'',mode)
if __name__=='__main__':unittest.main()
