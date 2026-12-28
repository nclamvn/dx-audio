# How DXW represents a weight

An invariant for this experiment is the exact 16-bit representation of every input weight after a round trip. An output that merely gives a similar answer would fail the file test. We can change the representation because each stored transform comes with an inverse.

## 1. Recenter the words

Let `w[i,j]` be the unsigned BF16 bit pattern rather than its floating-point value. The encoder estimates row shifts from the mean of `w & 0x7fff` and optional column corrections from differences between column and matrix means. The [predictor](codec/predict.hpp) specifies rounding, clipping and when to store the column vector.

```text
u[i,j] = (w[i,j] - 8 * row[i] - col[j]) mod 65536
w[i,j] = (u[i,j] + 8 * row[i] + col[j]) mod 65536
```

For example, with row offset 1 and zero column correction, the word 0x3c01 becomes 0x3bf9. Adding eight restores 0x3c01. Arithmetic is on words, so carries across bit fields are allowed. The decoder uses the stored offsets. It never needs the original means. Translation modulo 65536 is bijective for each fixed pair of offsets.

## 2. Code the exponent conditionally

Keep the sign and seven fraction bits of the translated word. Two high fraction bits select one of four contexts without an extra context stream. Within a tile of up to 65,536 weights, the [rank encoder](codec/pulse.hpp) counts exponents in each context, breaking ties by smaller exponent. Each context uses a region of a 64-byte lookup table. Two masks distinguish ranks 0, 1, 2 and escape. Ten continuation levels and a final byte stream preserve the remaining cases. Wide modes allow literal exponent values. Together the side streams identify the exponent for every lane. Restoring the lane order and undoing the translation recovers the original BF16 word.

A generic R54 block can fall back to raw words. The specialized DX63 repacker checks for modes 4–7 and a width divisible by 256. It is designed around the pinned model and can reject unsupported matrices. The [R54 reference](codec/R54.md) describes the predecessor format.

## 3. Decode next to the dot product

[Repacking](src/make.cpp) groups 256 weights into a 320-byte primary area. The first 64 bytes hold four pairs of masks. Four 64-byte strips hold sign and fraction data. Each matrix starts on a 64-byte boundary. Offsets, lookup tables and the byte-rounded exception streams contribute additional bytes. Quoting the primary area alone would undercount storage.

The [runtime](src/bridge.cpp) maps the compressed file read-only. For a single token, the [AVX-512 kernel](src/kernel.hpp) restores BF16 values in registers, then uses BF16 dot products with FP32 accumulation. Prompt processing and embedding lookups can materialize a tile in scratch memory. The runtime tests prefetch distances on groups of sampled tiles. Fixed prefetch sometimes wins, including on the 7B layer test. This is a heuristic.

[The envelope](src/envelope.py) retains the data needed to rebuild both original safetensors headers and the order of the tensors. [The checker](src/proof.py) streams matrix bytes, restores the vector words and checks both complete files against their pinned lengths and SHA-256 digests.

## 4. Separate space, speed and causality

For equal-length paired trials, the pooled speedup is `sum(stock_seconds) / sum(dx_seconds) - 1`. This differs from averaging the speedups of individual pairs. The bootstrap draws pairs with replacement. Memory is the average of per-process high-water marks. File size saving, RSS reduction and throughput gain answer three distinct questions.

On the 253 matrices in the [prestudy](archives/DXW5-V6.3-Prestudy.zip), four-context coding used 10.72830 bits per matrix weight without the shifts, 10.62279 with rows and 10.58089 with rows plus selected columns. The experiment used the earlier layout and excluded vectors and packaging. It isolates a compression effect. A claim about token speed needs a complete runtime test.

## Prior work and open questions

[DFloat11](https://arxiv.org/abs/2504.11651) studies lossless weight compression. [ZipServ](https://arxiv.org/abs/2603.17435) fuses GPU decompression and matrix multiplication. [IsoMoE](https://arxiv.org/abs/2611.27604) studies lossless experts in hybrid inference. [cmx](https://labs.scale.com/blog/cmx-lossless-compression) also studies exponent dependencies. The contribution under test here is the specific combination of reversible shifts, conditional ranking and the CPU layout. These projects have not been compared on a common host in this release.

The central question is when lower memory traffic offsets decoding cost. The next tests should vary memory bandwidth, independent prompt sets, CPU families and full non-Qwen models. A fixed-layout ablation and a stronger BF16 implementation should use identical scheduling. No priority or state-of-the-art claim is made.
