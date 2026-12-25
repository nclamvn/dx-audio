# Gate V3.6 · Preregistered decision · 25 December 2026

The deliverable is an offline feasibility study. No V3.6 bitstream, no changes to V3.3 profile 44, no additive credit for V3.5 or any other gate. Retain every original file in gate34/panel.json (10 primary) and gate35/transfer.json (8 secondary) with the same hashes as gate35/observed.json. Both sets have been seen before. Report the second separately as a robustness check only.

The primary denominator is 12,917,981 V3.3 bytes on these ten files. Require at least 1,032,944 net bits on this panel. Equivalently, a physical candidate would have to occupy at most 12,788,863 bytes. Keep the same relative hurdle for secondary. Do not choose files or settings after scoring. Require exact reproduction of the V3.3 archives, successful byte comparisons of restored MP3s, and a reconciled ledger on both panels.

## Scope

Use the difference between the cost of every arithmetic decision in V3.3 and the signed, capped coefficient decisions measured by V3.5. Expected primary mass 17,353,257.85 bits. Assign every remaining decision to its source field, including escapes, length and extension paths, any tags charged to arithmetic coding, side information, scalefactors, padding, bitrate and ancillary data. Keep uncoded bytes, framing, residual precision and capped coefficients separate. Compare each file to the two V3.5 costs and counts. Treat this total as a cost, never as available savings.

## Procedure

Observe only the original decoder. All side information in a proposed context must be known before its target. Collapse all escape probabilities for a logical symbol into its full baseline cost. Maintain all original states on the observed history. Assess normalized adaptive models, using both sequential and field-specific features. Lock the exact scoring code, mixture and granularity before evaluating any alternative on the trace. Report per-field diagnostics, online net estimate and optimistic fixed-mixture envelope. Do not count multiple models' savings on the same decision. Use a single predeclared online combination. No training across files. No exclusions or zeroing losses.

Deduct a planning allowance per file of 128 bits plus ceil(10 + sum_scales / ((2^29 - peak_scale) ln 2)), using the frozen arithmetic record for the whole file as in V3.5. Also show zero-cost sensitivity. This allowance is not a guaranteed bound on future coding error. The optimistic comparison grants free per-file parameter selection with hindsight and no charge. It applies to the locked predictor family only.

Advance to a separate implementation gate only if both net hurdles and integrity checks pass. If the primary optimistic envelope is below target, stop this family. Otherwise report feasibility as unestablished when either online hurdle fails. This preflight cannot verify file sizes or a runtime gate for a future codec.
