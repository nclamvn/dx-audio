# From audio to model weights

The initial question was how the same musical relationships might survive a change of notation. The subsequent experiments ask a stricter question about a digital file. Can a different representation reconstruct every input byte? The predictors and coding schemes differ across the three media.

| Stage | Where to look | Scope |
|---|---|---|
| DX-Audio V1–V2 | [Original repository](https://github.com/nclamvn/dx-audio) | Lossless MP3 recompression and a ten-track evaluation |
| V3, V4 and DXW V5.0–V5.2 | [Source snapshot](archives/DX-to-V5.2.tar.xz) | Audio predictors, JPEG experiments, model compression and initial inference |
| V5.3–V5.5, V5.7 companion studies, V5.9, V6.0 and V6.1 review | [Additional experiments](archives/DXW-experiments.tar.xz) | CPU experiments, a Mac port, quantization probes, larger model studies and retests |
| V5.6, V5.7, V5.8, V6.1 and V6.2 | [Build dependencies](archives/DXW5-V6.2.zip) | Nested source releases used by the current build |
| V6.3 design | [Prestudy](archives/DXW5-V6.3-Prestudy.zip) | Shift and context ablations, including a negative timing result |
| V6.3 implementation | [Source](src) and [codec excerpts](codec) | CPU runner, layout, kernels and restoration |
| V6.3 measurements | [Validation](archives/DXW5-V6.3-Validation.zip) and [tables](benchmark) | Original recorded measurements and the incomplete ninth pair |

The early tree in this Hugging Face package includes the DXV2 compatibility fix and two updates to historical build scripts. See HF-COMPATIBILITY.md inside DX-to-V5.2.tar.xz for the file changes. The original snapshot came from local research revision `82c7da949451c3ebb1c4bb7e12e9cb66850bcaef`. Older documents may refer to local commit IDs or paths that do not exist in the public repository. They are preserved as historical records. The public release does not import private Git databases or author metadata. Unpack each historical archive in its own empty directory.

The additional experiments are a source and measurement collection. Old binary logs, rendered graphics, duplicate bundles, local checkout paths and original media are omitted. Some archival checks expect the original environment or separate companion ZIPs. Use the current [reproduction guide](REPRODUCE.md) for the tested release. To keep the builder self-contained the older nested build packages were repacked with fresh checksums, excluding nonessential historical logs and illustrations. The checked-in codec excerpts show the predictor, rank coding and disk layout used by those builds.

The validation and prestudy ZIPs retain their original byte content. The public wrapper adapts the archive location, supplies an offline checker, handles an unset PYTHONPATH and validates the restore destination. The V6.3 experiment sources in src are unchanged. No earlier experiment is pooled into the primary 6.3 result.
