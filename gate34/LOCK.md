# Model and timing lock · 25 Dec 2026

V3.4 always uses mask 11. It starts at V3.2 profile 6, preserving its main time predictor and residual model. It spends the V3.3 correction budget on interchannel features. V3.3 profile 44 remains a separate reference. The two matched factors are the new pair features (bits 1 and 8 together) and explicit mid/side separation (bit 2). The other masks are 2, 9 and 0. Disabling the pair features preserves stereo predictors inherited from V2 through V3.2. Mask 0 should match V3.2 at the payload level.

Selection used five old V3.3 stereo clips only. The full bank with the two continuous features saved 204 bytes from 1,881,646 for V3.3. With these two features removed it saved 92. A smaller bank lost bytes early and is excluded. Remaining exploratory runs on older clips cannot alter this choice. The projected gain of this approach on these five clips is 2.27% relative to V2, below 3%. Still test the chosen model on all ten new songs. A 3% gain is a target, not a forecast.

Main panel SHA-256 706d2fd8fc1f391fcba79ebe53915f87cd97ceaf7fad0b1ef8c88e72d1f74bfa. Never change the panel or the model after this point. Timings on the current host are sensitive to CPU placement. Pin each V2/V3.4 pair to the same logical CPU. Do not run non-paired codec jobs at the same time as primary pairs. Retain every observation. Reference and ablation timings are outside the gate.

For each file first perform a model-only run with binary cost accounting. Next write V2 and V3.4, with decoding after each. Run reference and controls separately. If development work is still running, let it finish before the paired speed trial.
