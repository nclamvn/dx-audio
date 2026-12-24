# DX-Audio • Gate V3.2 • 25 December 2026

Freeze this plan before any new-panel DX measurement. Development uses the five smallest MP3s by size in gate31/holdout.json. Keep E (CTD with end correction, profile 3 of V3.1b) as the nested reference. Test fast and slow residual histories separately and a causal combination. Use only already decoded coefficients or data available to the decoder. Select one configuration on development data and record it with the panel before any holdout DX runs. No per-file trial selection, dictionary or adjustment on holdout results.

## Independent panel

Use the first ten eligible new authors in a local OpenGameArt catalog, ordered by SHA-256 of the slug with suffix -file2 or -file3 for secondary MP3 links (at most three per page). Use only direct files from single-license CC0 pages. Require 200,000 to 2,800,000 bytes, duration ≥15 seconds, MP3 at ≥32 kHz and a clean FFmpeg decode. Exclude prior file hashes and case-folded uploader names in benchmark/tracks.json, gate3/holdout.json, gate31/holdout.json and both gate31b panels. Freeze URLs, sizes and digests. A retrieval failure before lock does not count as an available file. If fewer than ten qualify, supplement with additional CC0 pages before lock. This convenience panel does not estimate all music. Describe channel and encoder coverage. Keep any recoded files or previously tested voice recording strictly outside the primary panel.

## Joint acceptance

1. Sum complete archives on the fixed panel. Require 100 × bytes(V3.2) ≤ 97 × bytes(V2) and strictly fewer bytes than E. Include header, profile and checksums. Separately report performance against raw MP3, file wins, regressions and the contribution above E.
2. Every V2, E and V3.2 file must decode in a fresh native process. Require source length, SHA-256, direct byte equality and cmp. No removal of failures. Check invariance of normalized features and rejection of damaged archives.
3. Before encoding V3.2, produce model-only estimates as in V3.1. Require every measured size within its computed ceiling and maximum absolute error ≤0.02 percentage points of source size. This scan is optional in normal operation and timed separately.
4. Speed budgets for this experiment are at most 3.0 × V2 median paired CPU seconds per file in **each** direction. Use the same host, one codec process per job, at most eight simultaneous jobs. Alternate V2-first and V3.2-first by manifest position. Time full in-memory wrapper plus native codec including integrity work. Exclude builds, external comparisons and file I/O outside the wrapper. Report wall time, p90, aggregate throughput and per-file values too. Keep E outside the timed pairs. This is a research budget chosen from prior cost, not a real-time guarantee.

All tests must pass to close the gate. A failure is a recorded result. A later revision needs a different validation set.
