"""Exercise the native DXV2 encoder and decoder without replacing v2/dx."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import benchmark
from v2 import codec

CXX = os.environ.get("CXX", "c++")
V2 = benchmark.ROOT / "v2"
INPUTS = os.environ.get("DX_AUDIO_INPUTS")


@unittest.skipUnless(INPUTS or shutil.which(CXX), "V2 native tests need a C++ compiler")
class V2Compatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        output = benchmark.ROOT / "output"
        output.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(prefix="test-v2-", dir=output)
        cls.addClassCleanup(tmp.cleanup)
        cls.build = Path(tmp.name)
        for name in ("upstream", "tables.hpp"):
            (cls.build / name).symlink_to(V2 / name)
        subprocess.run([sys.executable, V2 / "generate.py"], cwd=cls.build, check=True)
        flags = ["-O3"]
        if os.environ.get("DX_AUDIO_SANITIZE") == "1":
            flags = ["-O1", "-g", "-fsanitize=address,undefined",
                     "-fno-sanitize-recover=all", "-fno-omit-frame-pointer"]
        cls.compiler = [CXX, "-std=gnu++11", "-DUNIX", "-Iupstream", "-I", V2, *flags]
        sources = ["upstream/" + f + ".cpp" for f in ("bitops", "aricoder", "huffmp3")]
        subprocess.run([*cls.compiler, "-w", "dx.cpp", *sources, "-o", "dx"],
                       cwd=cls.build, check=True)

    def test_shared_history(self):
        source = Path(__file__).with_name("v2_extra.cpp").resolve()
        subprocess.run([*self.compiler, source, "-o", "extra"], cwd=self.build, check=True)
        subprocess.run([self.build / "extra"], check=True)

    def test_archived_silence(self):
        # Eight silent MPEG-1 Layer III frames. Packed once with 72e1768.
        raw = (bytes.fromhex("fffb9000") + bytes(413)) * 8
        legacy = bytes.fromhex(
            "445856320000000000000d089a47a3df42d2df0636e1096af032881fe4f1e227"
            "cc8b1e8123eb05b1f7b02828573a69b0310fb2bf4166ee9b5bc9317826c20c11"
            "c19874de62f75dcb98e101fa44570a0900000000000008ff0782aa9056f68d24"
            "0000161a819ec8007c20")
        with patch.object(codec, "home", self.build):
            self.assertEqual(codec.unpack(legacy), raw)
            self.assertEqual(codec.encode(raw)[0], legacy)

    @unittest.skipUnless(INPUTS, "Set DX_AUDIO_INPUTS to run the two CC0 regressions")
    def test_published_streams(self):
        _, refs = benchmark.load()
        for name in ("cave-explorer", "glowsphere"):
            with self.subTest(track=name), patch.object(codec, "home", self.build):
                ref = refs[name, "V2"]
                raw = (Path(INPUTS) / (name + ".mp3")).read_bytes()
                self.assertEqual(benchmark.digest(raw), ref["sha256"])
                packed, _ = codec.encode(raw)
                self.assertEqual(len(packed), int(ref["stored_bytes"]))
                self.assertEqual(benchmark.digest(packed), ref["packed_sha256"])
                self.assertTrue(codec.unpack(packed) == raw, "Recovered MP3 differs")


if __name__ == "__main__":
    unittest.main()
