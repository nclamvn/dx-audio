# V3.6 · Scoring lock before any alternative likelihood run

The baseline ledger on the primary panel was inspected to identify expensive fields. Neither that breakdown nor the traces are held-out tests. All model code is fixed in this commit before running the alternatives. Use the decision rule in PROTOCOL.md and a single predeclared score on both panels. The core decisions, all non-arithmetic bytes and the reference codec are frozen.

## Observation

Read the 32 logical fields in observe.names[1:] at the unmodified decoder's call sites. See build.py for the exact side descriptors. The observer aggregates every escape and final arithmetic subdecision into one symbol cost. All projected distributions use the declared source alphabet even if some labels are impossible in a particular state. Reserved mass can hurt the alternatives. Extension lengths, uncopied tail bits and the cross-channel extension path are disjoint. The V3.5 capped magnitude and sign events go only to bin zero for reconciliation. A trace record contains the baseline cost, field, value, alphabet, channel class and eight descriptors. Only fields known before the symbol, and history updated after each symbol, may determine the forecast. For tail bits the prefix excludes the current bit. Original models continue learning on the actual prefix regardless of the assigned alternative likelihood.

## Likelihoods

Use two bijections to the ordered alphabet. One is the decoder label itself. The other ranks by absolute distance to a known forecast, with ties broken toward smaller labels. The rank of y at distance d>0 from r in an alphabet of size n is

    1 + min(d-1,r) + min(d-1,n-1-r) + [y>r and d<=r].

Rank zero denotes the reference. Centering retains distance ordering for a common translation away from alphabet edges. Both paths are normalized products of binary conditional probabilities. Raw splits use balanced intervals. The centered tree first tests small ranks in increasingly wide groups, then balances. Each representation supplies two forecasts, an adaptive logistic combination of 32 context counts and a hierarchy of seven binary frequency estimates with smoothing. These four forecasts are compared to frozen V3.3 on the same symbol. A decoder could reproduce both representations after each complete symbol. Only decisions on the current tree path, whose prefixes are already known, can update it within a symbol. Features include past values and runs, already decoded channel and band data, and matched histories. No current baseline probability or current outcome is an input to a predictor. Use the exact hash capacities, update schedules, reset rules and field contexts in context.hpp and model.hpp. All state starts afresh per file.

Divide the five probabilities by the base likelihood. Start a separate bank for each file, field, decoder channel class and min(4,ceil(log2(alphabet))-1) bucket as implemented by bucket(). Use 31 fixed mixtures per bank, with uniform prior. There is pure baseline, each alternative diluted with baseline at alternative weights 1/64, 1/4, 1/2, 3/4, 15/16 and 1, and all six equal-weight alternative pairs. Evaluate the log of the mean of likelihood products. This equals cumulative gains from sequential posterior updates. Individual diagnostics average the baseline and the six dilutions for just one representation and predictor. Never add those diagnostics.

## Decision envelope

For the same bank, grant hindsight choice of any fixed convex weights u over the five likelihoods. If R_i is a vector of likelihood ratios, L(w) = sum log2(w dot R_i) and w is positive, Jensen on the ratios followed by maximizing a linear form gives

    L(u) <= L(w) + n log2(max_j sum_i R_ij/(w dot R_i) / n).

Use uniform initialization, 64 multiplicative iterations with a 1e-12 floor, stopping below 0.02 bit primal-dual gap per bank. Retain the best feasible score including the grid and lowest upper value. Add one bit per file for numerical slack. This is a floating-point estimate of a mathematical bound, not interval arithmetic. The envelope covers the locked Bayesian grid score since that sum of products never exceeds the best fixed grid product. Other predictors and switching policies are outside the bound.

Report every file including losses, cost by field, and a sensitivity check holding both tag fields unchanged with the full charge retained. Also examine the scores with zero charges, and leave out each file in turn at the same relative threshold. These checks cannot replace the primary score.
