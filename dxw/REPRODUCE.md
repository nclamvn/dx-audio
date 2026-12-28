# Reproduction guide

Run commands from the directory containing this file. Use a fresh checkout. The code assumes a trusted local work directory, trusted model files and regular Python without optimizations. Keep working data out of version control.

## 1. Audit the published numbers

```bash
python3 -B verify.py
```

Use CPython 3.12 for the exact original summation and CSV formatting. No model or third-party package is needed. The output should end with **10.580679 bits/weight, +14.27% decode throughput and 32.03% peak RSS reduction**. The command verifies checksums, recalculates summaries in a temporary directory and checks the IDs and SHA-256 values of corresponding outputs. A hash over saved data cannot verify how an original experiment was conducted.

On Linux, the original validation and preliminary experiments can also be checked separately.

```bash
mkdir scratch
unzip -q archives/DXW5-V6.3-Validation.zip -d scratch
unzip -q archives/DXW5-V6.3-Prestudy.zip -d scratch
(cd scratch/DXW5-V6.3-Validation && bash check.sh)
(cd scratch/probeDX && bash check_results.sh)
```

The validation ZIP contains per-step JSON records in results, stderr and launch metadata in logs, a partial trace in incomplete and tables in stats. The original folders use their archived names. Their manifests cover those snapshots. The top-level manifest covers this publication.

## 2. Build the CPU runtime

Reference host: Linux x86-64, Intel Xeon Platinum 8573C, GCC 14.2, OpenMP, Python 3.12. The runner expects logical CPUs 1 through 8 in the affinity mask, AVX-512 BF16, BW, VBMI, VBMI2 and BMI2. It will not run natively on Apple Silicon. A Linux machine with at least 16 GiB RAM and 35 GiB free disk is recommended for the 3B build. Use a dedicated host for timing.

Install Bash, GNU coreutils, g++, libssl-dev, libzstd-dev, zstd, curl, tar, unzip, taskset, a Python 3.12 executable named python and pip. Setup installs pinned build tools into a local dependency directory. Consult [the model card](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) and [pinned files](benchmark/source.json) before downloading. The reference llama.cpp tree is extracted from the source of llama-cpp-python 0.3.38, whose URL and SHA-256 are recorded in [hardware.json](benchmark/hardware.json).

```bash
bash work.sh setup
bash work.sh proof
bash work.sh chat "Why can fractions have different forms?" --tokens 128
```

Setup expands the nested build chain in a new work directory. It downloads the pinned official shards, verifies them, constructs the stock GGUF control and builds work/build/weights.dx63. The conversion routine may remove temporary downloads it created in this new directory. Setup will refuse to overwrite an existing work directory. To write the reconstructed files for independent comparison, use a fresh empty path.

```bash
destination=$(mktemp -d)
bash work.sh restore "$destination"
sha256sum "$destination"/*.safetensors
```

Compare both digests and lengths with [proof.json](benchmark/proof.json). The tensor payload has 6,171,877,376 bytes, distinct from the two file lengths including headers. The proof streams the recovered matrices and vectors and reconstructs the original order and headers.

## 3. Collect new measurements

```bash
bash work.sh bench
bash work.sh full
bash work.sh analyze
```

The first command measures a pilot, 30 short pairs, four cold starts per arm and four control groups. The second runs a separate 30-pair long protocol and may take hours. The driver reuses completed files with matching settings and executable hashes in the same work directory. For an independent run, start from a new checkout. New results go to work/results and work/stats. Compare against the published [protocol](src/protocol.json) and record mismatches, hardware and interrupted trials.

| Arm | Weights and compute path |
|---|---|
| S | BF16 with the original llama.cpp CPU implementation |
| F | BF16 with the DX work schedule |
| A | DXW 6.2 |
| D | DXW 6.3 |

The same driver selects greedy tokens. A fixed run of 2,048 decode steps checks 2,049 outputs including the prefill result. [bench.py](src/bench.py) records the timer and high-water mark. [collect.py](src/collect.py) uses pairs as units, with random seed 6302 and 20,000 bootstrap draws. Report prefill separately. Decode time excludes startup and the driver's hash comparison. Results through first EOS are a separate view of the same pairs.

## 4. Optional model probes

`bash work.sh layers` downloads model slices for matrix-only comparisons. Availability depends on upstream access, HTTP range support and each model's terms. `bash work.sh audit q7 q8 q14` is an experimental streaming check with about 61 GB of network traffic. That audit was not completed for this release. Neither command measures full-model decode throughput on those models.

## Publication check

The public build chain was compiled on Linux through the four CPU executables, converter and verifier, without downloading the weights again. The checked stock and patched GGML source digests agreed with the experiment. Library archives and linked executables produced different hashes on this rebuild. The historical locks identify the original run. A bit-reproducible binary build has not been demonstrated. No new token timings were added during packaging.
