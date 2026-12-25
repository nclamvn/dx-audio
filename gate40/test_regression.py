"""Negative controls for the trace reader and the acceptance comparator."""
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import verify as v


class AdapterTest(unittest.TestCase):
    def replay(self, data):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root) / "sample.trace"
            src.write_bytes(data)
            return subprocess.run([v.HERE / "build/replay", src], capture_output=True, timeout=30)

    def test_length(self):
        for data in (b"", b"x", bytes(33)):
            result = self.replay(data)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"length", result.stderr)

    def test_records(self):
        def record(field=1, value=0, alphabet=2, channel=0, bits=1., pos=0, depth=0):
            return struct.pack("<d12H", bits,field,value,alphabet,channel,pos,0,depth,0,0,0,0,0)

        self.assertEqual(self.replay(record()).returncode, 0)
        for bad in (record(field=0),record(field=33),record(value=2),record(alphabet=1),
                    record(alphabet=290),record(channel=16),record(bits=float("nan")),
                    record(bits=-1),record(field=24,pos=578),record(field=25,depth=14),
                    record(field=32,depth=13)):
            result = self.replay(bad)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(result.stdout)

    def test_comparator(self):
        ref = v.old.csvread(v.OLD / "scores.csv")
        self.assertEqual(v.differences(ref, ref), 0)
        for corrupt in (ref[:-1], ref[1:]+ref[:1], ref+[ref[-1]]):
            with self.assertRaises(ValueError):
                v.differences(corrupt, ref)
        for key, value in (("field","0"), ("contexts","-1"), ("symbols","-1"),
                           ("causal","nan"), ("upper","inf"), ("raw_mix","-999999"),
                           ("lower",str(float(ref[0]["lower"])+2e-6))):
            corrupt = [dict(ref[0], **{key:value})] + ref[1:]
            with self.assertRaises(ValueError):
                v.differences(corrupt, ref)


if __name__ == "__main__":
    unittest.main()
