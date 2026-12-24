# Gate V3.5 · Feasibility before implementation · 25 December 2026

Freeze V3.3 profile 44 as the exact reference. No new audio codec until this gate passes. Offline probes read decisions from the existing decoder and assign alternative probabilities. They must not emit a new compressed stream. The main experiment uses all ten original files in gate34/panel.json, kept byte-for-byte. Original V2 and V3.3 physical sizes and hashes are frozen in gate34/paired.json and gate34/V33.json. Do not mistake these previously measured recordings for an unseen validation set.

## Main threshold

V2 totals 13,187,038 bytes. V3.3 totals 12,917,981 bytes. The integer target for 3% is 12,791,426 bytes. It would require 1,012,440 bits versus V3.3. Keep the owner's stricter 1,032,944-bit requirement versus V3.3 (129,118 whole bytes). That means at most 12,788,863 bytes. No relaxed threshold and no dropping losses.

## Hypotheses and method

Test contiguous groups of 4, 8, 16 or 32 coded quantized coefficients in traversal order. Never span an uncoded gap, channel or granule. Use only preceding groups, past granules and an already available first channel. Coefficients here have magnitude capped at 15. Leave extension bits and all other streams unchanged. Compare a signed primitive integer vector, its nonzero support, relative sign patterns, and online probability corrections using normalized local agreement. Include reversal, common polarity and alternating polarity where appropriate. Do not treat a shape match as saved bits. Charge reference choice, transformations and amplitudes via normalized probability weights. Compare to the actual conditional V3.3 forecasts, including history and context.

Measure (1) free matches as a diagnostic only, (2) a causal log-loss mixture using no future information, (3) an optimistic mathematical envelope for any fixed convex mixture of these experts within the prespecified contexts. Allow hindsight even on each file for (3). Keep one width per file in that bound. Lock precise contexts, mixture grid and evaluation code before scoring any trace. For the causal route choose a single width on the pooled primary panel, with a 16-byte per-file reserve and a conservative arithmetic precision allowance. The best hindsight mixture is never the achieved score. Do not add gains from overlapping descriptions.

## Reproduction and decision

Re-decode every V3.3 archive in a distinct process, verify archived hashes, recovered size, SHA-256, equality and cmp. Check prefix order, event counts, probability costs, causal invariances, corruption handling and the optimistic bound on small examples. For a separate transfer check, use the rank-1 file in each of the same FreePD snapshot directories where rank 1 is at most 2,000,000 bytes under the V3.4 ordering (rank 0 was used in V3.4). No ranking by music or measured compression. Use the frozen V3.3 encoder only, verify all recoveries and use the same width and parameters. Report transfer as a separate fraction of its own V3.3 bytes. All file-local adaptive states restart.

Advance to a new codec only if the causal primary estimate after costs reaches 1,032,944 bits, the transfer rate meets the same relative hurdle, and all integrity checks pass. If the favorable envelope is below threshold, stop this family. If only the envelope reaches it, mark feasibility unestablished. An offline score cannot establish physical archive sizes or the 3× runtime gate for a future codec. Do not change the incumbent. No claim of a universal compression limit.
