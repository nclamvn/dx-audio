# Scoring lock · 25 December 2026

This supplements PROTOCOL.md before the first music trace is scored. All quantities are in bits. Input order and boundaries come from V3.3 header and region decisions. Trace frequencies are those of the observed binary event, the sign is absolute. For a possibly inverted binary outcome b, the prior probability of one is (b ? f : 65536-f)/65536. The current outcome cancels out of this identity. Replay all base updates, including for decisions whose likelihood is replaced. All other factors stay in place.

## Group hypotheses

Reset at file boundaries. Read each run in descending position order, chopping at width 4, 8, 16 or 32 and keeping its short tail. Use up to five equal-weight reference slots, even if some coincide. Use the prefix of an adjacent full block where contiguous, corresponding positions in either of the two last lines of this channel and block class, the last completed first channel when on the second channel, and the most recent full successor of a matching adjacent full block. Uncoded history positions default to zero. Successor keys include line format, vector divided by gcd and oriented with first nonzero positive. Look up before updating. Missing expert inputs revert to the base.

* R0 is one. All other R are ratios to the exact V3.3 probability on the realized group.
* R1 takes uniform direction, independent uniform sign flips for even and odd indices, and a uniform positive integer multiple of the primitive vector with peak at most 15. Zero maps to zero. Sum all aliases. A template incompatible with the current table wastes mass.
* R2 takes uniform direction and replaces only zero indicators by the exact support. R3 replaces only signs where both values are nonzero, with the same direction and parity prior as R1. Other decisions keep their base probabilities.
* R4, R5 and R6 recalibrate binary forecasts against the preceding same-class line, the contiguous full neighbor or the first channel. Features use prefix Gram sums of squares and products, binned signed squared correlation, relative predicted energy, channel and stereo class, event kind, prefix occupancy and a bin of the forecast. For sign decisions magnitude is already known. The cell adds a clipped past residual divided by 8 plus accumulated Bernoulli variance, scaled by p(1-p). Round at denominator 65536, then learn, halving statistics above 128 variance units. See model.hpp for the fixed bins.
* Exact free hits count the entire V3.3 cost wherever R1 > 0 with an available reference, separately for groups with at least two active positions. This has no selection cost and is diagnostic only.

## Accounting and bound

128 contexts per file and width. Cross four channel/stereo classes with two block classes and two four-bin occupancy measures (preceding line and adjacent block, absent counted as empty). Occupancy is empty, positive up to half, more than half below full, or full. In each context take the equal-prior Bayesian combination of pure V3.3 and 36 models. Each model combines one of R1 to R6 with R0 at expert weight 1/4096, 1/256, 1/16, 1/4, 1/2 or 15/16. The log mean of the products of group ratios equals the sum of online mixture log ratios by telescoping posterior updates. Per-family diagnostics use just seven alternatives. Grid is hindsight best per context.

For any fixed convex weights u in one context, write L(u) = sum_i log2(u dot R_i). For strictly positive trial weights w, Jensen on the ratio gives

    L(u) <= L(w) + n log2(max_j sum_i R_ij/(w dot R_i) / n).

The average ratio is linear in u and therefore maximized at a vertex. Evaluate up to 48 times, using normalized multiplicative updates floored at 1e-12. Retain the best primal (including grid) and smallest upper value, stopping if the gap falls below 0.05 bit. Divide each row by its maximum, restoring offsets. Add one bit per file to the upper total as a numerical margin, not a formal floating-point certificate. Give the bound any single width per file, separate weights per context per file, no overhead. It bounds only these experts under those choices. The causal grid mixture itself costs at least as much as the best hindsight grid model. A more general changing policy is outside this bound.

For the causal estimate deduct 128 bits per file and ceil(10 + sum_scales / ((2^29 - peak_scale) ln 2)) on all original V3.3 arithmetic events as a planning allowance. This is not a guarantee for an unbuilt arithmetic coder. Never clip losses. Maximize primary total net, break ties toward smaller width. Retain this one width for transfer with threshold 1032944 / (8 * 12917981) times its own V3.3 bit total. Apply PROTOCOL.md. No trial on transfer may change the decision rule.
