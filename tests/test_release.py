import unittest
from unittest.mock import patch

import benchmark
from v1 import dx
from v2 import codec


class ReleaseTests(unittest.TestCase):
    def test_source_lock(self):
        benchmark.verify_sources()

    def test_totals_and_target(self):
        tracks, refs = benchmark.load()
        self.assertEqual(sum(t['bytes'] for t in tracks), 25337423)
        self.assertEqual([sum(int(refs[t['id'], m]['stored_bytes']) for t in tracks)
                          for m in benchmark.METHODS], [19419009, 18788409, 18552563])
        for t in tracks:
            packed = [int(refs[t['id'], m]['stored_bytes']) for m in benchmark.METHODS]
            self.assertGreater(packed[0], packed[1])
            self.assertGreater(packed[1], packed[2])
        self.assertEqual([t['id'] for t in tracks if int(refs[t['id'], 'V2']['stored_bytes'])
                          * 100 <= t['bytes'] * 65], ['go-lucky'])

    def test_reject_corrupt_stream_before_decoding(self):
        for api, entry, magic, prefix in [(dx, 'run', b'DXV1', b'DV'), (codec, 'core', b'DXV2', b'DW')]:
            data = prefix + b'test'
            header = codec.header.pack(magic, 4, codec.digest(b'test'), codec.digest(data))
            with patch.object(api, entry) as core:
                for bad in (b'', header, header + data[:-1], header + data[:-1] + b'0'):
                    with self.assertRaises(ValueError):
                        api.unpack(bad)
                core.assert_not_called()

    def test_wrong_decoded_bytes(self):
        data = b'DWtest'
        packed = codec.header.pack(b'DXV2', 4, codec.digest(b'test'), codec.digest(data)) + data
        with patch.object(codec, 'core', return_value=b'fail'):
            with self.assertRaises(ValueError):
                codec.unpack(packed)


if __name__ == '__main__':
    unittest.main()
