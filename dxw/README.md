# DXW 6.3 · Lossless BF16 inference on CPU

[Tiếng Việt](README.vi.md) · [How the codec works](METHOD.md) · [Reproduce](REPRODUCE.md) · [Eight long runs](benchmark/extended.csv) · [Research archive](HISTORY.md) · [47 run groups on Hugging Face](https://huggingface.co/datasets/nclam/DXW-6.3-CPU-Benchmark)

Can we move fewer bytes from memory and still reconstruct the exact weights in time to generate the next token? DXW tests this on **Qwen2.5-3B-Instruct**. It stores a reversible representation of the BF16 words and decodes blocks in the CPU matrix–vector kernel. The original model is downloaded separately.

**Interim result.** The complete DX file used 10.580679 bits per weight. Decode throughput increased by 14.27% and mean peak process memory fell by 32.03%. The planned 25% throughput gain was reached in 2 of 8 long pairs. The run stopped during pair nine of 30. The incomplete trace is preserved separately.

| Measurement | Stock BF16 | DXW 6.3 | Change |
|---|---:|---:|---:|
| Storage, bytes¹ | 6,171,877,376 | 4,081,415,874 | −33.87% |
| Mean process peak, GiB | 6.06 | 4.12 | −32.03% |
| Decode, 8 pairs × 2,048 steps | 5.70 tok/s | 6.51 tok/s | +14.27% |
| Through first EOS, same pairs | 5.86 tok/s | 6.83 tok/s | +16.67% |
| Decode, 30 separate pairs × 16 steps | 6.57 tok/s | 8.34 tok/s | +26.95% |

¹ Raw BF16 tensor bytes versus the complete DX file, including tokenizer, index and restoration metadata. The original two safetensors files including headers total 6,171,926,992 bytes. Both reconstructed file hashes matched. See [source revision](benchmark/source.json), [storage](benchmark/storage.json) and [restoration records](benchmark/proof.json).

## Check the result locally

With Python 3.12, no weights, network or AVX-512 are needed after download.

```bash
git clone https://github.com/nclamvn/dx-audio.git
cd dx-audio/dxw
python3 -B verify.py
```

The checker verifies file hashes, compares token IDs and full-logit hashes, recomputes the published tables and checks the archived shard digests against the pinned model manifest. A new weight round trip requires the [native build](REPRODUCE.md). Download [the Vietnamese report](DXW5-V6.3.html) and open it locally for the per-run chart.

## What the experiment establishes

* One shared Intel Xeon Platinum 8573C, eight pinned threads, batch one, greedy sampling, FP32 KV cache, context 4,096. The BF16 arm uses the unmodified llama.cpp CPU path from the pinned source, with a common measurement driver. Three prompts repeat in a fixed sequence. Each arm runs in a separate process.
* The primary fixed-length test continues after EOS. Throughput is total decoded steps divided by their total time, excluding prefill. DX won 7/8 pairs. Individual gains range from −7.60% to +35.33%. A paired bootstrap with 20,000 draws gives an exploratory 95% interval of +5.02% to +24.23%. The interrupted run and repeated prompts limit generalization.
* All 16,392 output comparisons matched, including eight initial prefill outputs. Each comparison checks a token ID and the SHA-256 of all 151,936 FP32 logits. The separate restoration check covers 3,085,938,688 parameters across 434 tensors.
* Four short [control groups](benchmark/control.csv) found +14.06% versus BF16 with DX scheduling and +1.86% versus DXW 6.2. The latter interval spans −7.51% to +12.97%. These measurements do not establish a consistent gain over 6.2.
* Other models have **layer measurements only** in this release. On seven matrices per model, gains against schedule-matched BF16 range from −15.73% on TinyLlama to +41.20% on Qwen3 8B. Those are matrix timings with synthetic activations. See [all arms and confidence intervals](benchmark/analysis.json).

## Research status

This is a research implementation for trusted inputs. Suggestions for replication on other CPUs, full-model measurements outside Qwen and counterexamples are welcome in [GitHub Issues](https://github.com/nclamvn/dx-audio/issues). Include a commit ID, compiler, CPU, thread affinity, prompt lengths and all paired timings. Do not upload private prompts or model files.

[Attribution and scope](NOTICE.md) · [Citation](CITATION.cff) · [Checksums](SHA256SUMS)
