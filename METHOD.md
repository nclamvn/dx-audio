# Method and experimental protocol

## What is being compressed

The input is an existing MPEG-1 Layer III file. The objective is to minimize the size of a reversible archive. The decoder must recover every byte, including metadata, padding and information beyond the audible signal. No PCM conversion, perceptual re-encoding, transcription or external audio dictionary is used.

## Codec lineage

Both builds retain a copy of [packMP3 at e61c119](https://github.com/packjpg/packMP3/tree/e61c11941552f4ffe6e219a847f441d9520d2e50/source). The code in each upstream directory is identical. The duplication keeps each frozen build self-contained. The scripts generate a local dx.cpp from the upstream parser, replacing coefficient coding calls and the stream identifier. Generated sources and compiled executables are excluded from Git.

- **V1** uses 16 context families. Predictors include frequency, local magnitude history, signs and the corresponding left-channel coefficient adjusted for the inter-channel gain difference. A mixture of log-count estimates supplies binary probabilities to the arithmetic coder. The model updates from already coded symbols in the same order on each side.
- **V2** uses 20 context families. It adds a per-channel match predictor over an eight-symbol rolling window, mid/side-specific contexts and probability calibration by coefficient category and frequency region. For eligible large right-channel coefficients outside mid/side coding, it predicts extension bits using the gain-adjusted left-channel magnitude. The rank and magnitude information required to recover the input is encoded.
- **Reference** uses the unmodified packMP3 1.0g command line with standard input and output. No wrapper or extra integrity header is added to the reference stream.

Read [V1 mixer](v1/mixer.hpp), [V2 mixer](v2/mixer.hpp) and [V2 integration](v2/generate.py) for the exact models. The bundled integer lookup tables fix the values used by both encoder and decoder.

## Archive layout

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 4 | ASCII DXV1 or DXV2 |
| 4 | 8 | Original byte count, unsigned big-endian |
| 12 | 32 | SHA-256 of the original MP3 |
| 44 | 32 | SHA-256 of the complete inner stream |
| 76 | variable | Inner stream starting with DV for V1 or DW for V2 |

The CLI checks the inner digest before invoking the native decoder and the original length and digest before writing output. The stored size includes all 76 header bytes. Shared decoder software and documentation are excluded.

## V2 compatibility

The last group of four small coefficients can start at position 574. The original V2 build stored the two extra positions (576 and 577) over the first four bytes of the left-channel match history. This was an out-of-bounds access that made the stream depend on compiler layout. The fix maps those positions to two little-endian words in that history explicitly. Giving them independent storage changes the published Glowsphere stream.

Thanks to [@olbboy](https://github.com/nclamvn/dx-audio/issues/1) for reporting the bug, testing old archives and proposing the shared-state fix. The compatibility reference is the [original V2 archive sizes and SHA-256 digests](https://github.com/nclamvn/dx-audio/blob/72e1768a1fb0cc8e98fdd375c3c388077df403e8/benchmark/results.csv). Earlier builds that produced different streams may still require their original decoder.

With a C++ compiler, the offline tests check the shared bytes and decode a small silent fixture packed by the original V2 code. To also run both affected tracks, put the exact files `cave-explorer.mp3` and `glowsphere.mp3` in `inputs/` and run from the repository root with a compiler that supports AddressSanitizer and UndefinedBehaviorSanitizer.

```bash
DX_AUDIO_INPUTS=inputs DX_AUDIO_SANITIZE=1 CXX=clang++ \
  python3 -B -m unittest discover -s tests -v
```

The test builds a separate codec, checks input and archive hashes, then compares the recovered bytes with each input. The published benchmark data stays unchanged.

## Evaluation

The benchmark consists of ten different MP3 files listed as CC0 by their contributors on OpenGameArt. No benchmark audio is embedded in this repository. Source hashes in [V1.sha256](V1.sha256) are relative to v1. Entries in [V2.sha256](V2.sha256) are relative to the repository root. These manifests support local integrity checks.

V1 was frozen before its benchmark. Its results and the packMP3 baseline were known when V2 was designed. The selected V2 configuration minimized the combined encoded size of two separate development recordings among three candidates. A third development recording was used for diagnostics. The ten benchmark tracks were excluded from configuration selection. V2 was frozen before measuring it on those tracks. This is an internal holdout evaluation with no third-party replication claimed.

For each file, the experiment compares the recovered stream with the input using a direct byte comparison, cmp, length and SHA-256. Each decoding process receives the archive independently. The public runner also verifies the packed stream size and SHA-256, which can flag a change in encoder behavior even if the recovered MP3 still matches.

The principal reduction is 100 × (1 − sum of archive bytes / sum of input bytes). The mean per track gives each recording equal weight. The 35% and 40% thresholds are also evaluated per file. Results describe this small convenience sample and do not establish a general compression bound or the isolated effect of any model component. Runtime comparisons need controlled hardware and scheduling.
