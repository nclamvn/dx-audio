# Gate V3.4 · 2026-12-25

Freeze this protocol and panel before measuring any DX model on these recordings. Score the whole original MP3 including ID3 and trailing bytes. Preserve V2 and V3.3 as released in f73d913141be69c311d420a117f6bdb3e5117b46. The development pool is old V3.3 audio only. Freeze one model before the new panel. No per-song selection, exclusions or retuning.

## Data

Ten whole stereo MP3s from the CC0 [FreePD snapshot](https://github.com/0lhi/FreePD/tree/cf011c7016595833b550a88ff127f089188b25f8). Take one file per top-level music folder in sorted folder order. For paths ending in .mp3 with size at least 500000, order by (max(0, bytes - 2000000), SHA256 of UTF-8 "DX34/" plus path). All ten rank-zero choices passed the stereo, MPEG-1 (32/44.1/48 kHz), duration at least 15 seconds and FFmpeg read checks. No transcoding, padding, trimming or removal of covers. Check whole-file hashes against earlier panels. Content identity across different arrangements or encodings is not established. Selection favours shorter files and does not represent all music.

## Decision

* Require 100 × sum(bytes V3.4) ≤ 97 × sum(bytes V2), using integer sizes. Report absolute and paired gains from V3.3 and the number of songs individually at 3%.
* Keep the paired median CPU ratio at most 3 in each direction as for V3.3. Additionally report pooled, p90 (nearest rank), maximum and every individual violation. Never claim compliance for every file if any ratio exceeds 3. Treat the stricter all-file limit separately.
* Verify length, SHA-256, direct equality and cmp for every archive in a separate native decode. Any failed or unmeasured round trip prevents acceptance. Check corruption, forecast and ablations. Do not count the cost model as a measured archive.
* Compare against V3.3 and a matched control with the new cross-channel predictor disabled, then one with explicit mode separation disabled. Isolate new effects from pre-existing stereo features. A model with both changes disabled is also a control. Record signed changes, including losses. A claim of incremental improvement requires a smaller pooled archive than the corresponding control.

## Timing and evidence

Each file starts from empty state. On each primary pair alternate which version goes first by panel index, V2 first at even zero-based indices. Single-thread native codecs. Up to eight independent workers. Include wrapper, subprocess, internal integrity checks and native CPU in each direction. Exclude compilation, forecast, file reads and writes outside the codec, external checks, and reference runs. Time directly with process CPU plus child CPU and record elapsed time as a diagnostic. One paired pass. Reject invalid timers. Report machine, compiler, flags and variability constraints. Estimate size by a probability-only pass before the primary archive is written, keeping the 0.02 percentage point per-input forecast check and upper budget from V3.3. Publish all observed sizes, hashes, timings and model selection rationale. Retain original gate thresholds on failure.
