# DX-Audio

**Related research** · [DXW 6.3 · Lossless BF16 inference on CPU](dxw/) · [Method](dxw/METHOD.md) · [Reproduce the benchmark](dxw/REPRODUCE.md) · [47 run groups on Hugging Face](https://huggingface.co/datasets/nclam/DXW-6.3-CPU-Benchmark)

Experimental lossless recompression of MPEG-1 Layer III files. DX-Audio uses the MP3 parser and arithmetic coding engine from [packMP3 1.0g](https://github.com/packjpg/packMP3/tree/e61c11941552f4ffe6e219a847f441d9520d2e50/source). It models quantized spectral coefficients and restores the original MP3 byte for byte, including its tags.

**[Tiếng Việt](README.vi.md)** · [Method and format](METHOD.md) · [Results](benchmark/results.csv) · [Track sources](benchmark/tracks.json)

## Benchmark

On ten held-out CC0 tracks, V2 saved **26.78%** of the original bytes. All 30 round trips matched the inputs exactly. The 35–40% aggregate target remains open.

| Method | Stored bytes | Reduction by total bytes | Mean reduction per file | Files saving ≥35% |
|---|---:|---:|---:|---:|
| Input MP3 | 25,337,423 | | | |
| packMP3 1.0g | 19,419,009 | 23.36% | 20.91% | 0/10 |
| DX-Audio V1 | 18,788,409 | 25.85% | 23.64% | 0/10 |
| DX-Audio V2 | 18,552,563 | 26.78% | 25.14% | 1/10 |

V2 saved 235,846 bytes relative to V1, at higher computational cost. The sample is small, mostly game music, with six contributors. One track accounts for 43.4% of the input. These are internal experiments on held-out recordings. External replication is welcome.

## Quick start

Run from the repository root on Linux with Python 3, Bash, a GNU++11 compiler and `cmp`. Tested on Debian 13 x86-64 with GCC 14.2 and Python 3.12. The main commands require no Python packages outside the standard library. The optional legacy experiment in `v1/basics.py` uses `zstandard`.

```bash
bash v2/make.sh
python3 v2/codec.py pack input.mp3 archive.dxv2
python3 v2/codec.py unpack archive.dxv2 restored.mp3
python3 v2/codec.py verify archive.dxv2 input.mp3
cmp input.mp3 restored.mp3
```

Use separate output paths that do not yet exist. For V1, use `bash v1/make.sh` and `python3 v1/dx.py` with the same subcommands. Each archive needs its matching decoder. Unpack before playing the recovered MP3. Losslessness applies to the input file. Audio discarded during earlier MP3 encoding cannot be recovered.

**Updating V2**

Run `bash v2/make.sh` again after updating the source. The CLI reuses an existing executable. The [compatibility fix for #1](METHOD.md#v2-compatibility) preserves the published DXV2 streams. Keep the original archives and verify recovered files before replacing anything.

**Research software.** Keep your original files. Use trusted inputs only. The native decoder has not been hardened for hostile data. The digests detect corruption and do not authenticate who sent the file.

## Reproduce

Run the source and recorded result checks offline.

```bash
python3 -m unittest discover -s tests -v
python3 benchmark.py
```

For a full rerun, use the exact CC0 MP3 files listed in [tracks.json](benchmark/tracks.json). The manifest gives each artist, source page, file URL and expected SHA-256. Save each original download as `inputs/<id>.mp3` without transcoding or changing tags. Audio is excluded from this repository.

```bash
python3 benchmark.py --inputs inputs --track eye-of-the-storm
python3 benchmark.py --inputs inputs
```

The runner verifies input hashes, builds all three codecs and compares both packed streams and recovered bytes against the recorded results. The full run can take several minutes. For details on the split and accounting, see [METHOD.md](METHOD.md).

## License and attribution

LGPL-3.0-or-later. See [LICENSE](LICENSE) and [COPYING](COPYING). The original packMP3 sources are copyright 2010–2016 Ratisbon University & Matthias Stirner. Their [original notice](v2/upstream/Readme.txt) and source files are retained in both frozen builds. The CC0 tracks have their own provenance in the manifest.
