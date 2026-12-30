# R7 · Can PO diagnose its own error?

**Cancellation was the strongest training signal for both polarizations, but on the held-out wing it missed 155 of 413 VV errors and 428 of 630 HH errors.** This is a diagnostic study only. No display or application changes.

Use the [R1 grids and reference](../R1/README.md), with [four-fin cuts](../R1/four_cuts.png), [two-wing cuts](../R1/wing_cuts.png), [per-look levels and differences](../R1/looks.csv) and [misses by depth](../R1/depth.csv). These are 1–3 GHz, elevation 0°, azimuths every 3°, 608 and 624 triangles, VV and HH. Codex's external cyclic EFIE used a fourfold increase in triangle count. A 0.5 dB mesh change screen reduces the data and cannot ensure physical accuracy. Miss means absolute PO error over 3 dB.

Use four fins only for choosing the feature and threshold. Search the 101 empirical percentiles of each feature for the maximum hit rate minus false positive rate, with strict greater than, selecting the higher threshold for a tie. Then freeze both and evaluate the two swept wings. These shapes share a body. This is a test of transfer to different attachments, without independent airframe validation.

- Mesh changes each fixed panel to the n=2 subdivision. Angle compares the next 3° bearing with wraparound. Frequency shifts the whole grid up 1%. Each feature uses absolute dB change.
- Extract complex surface, edge and later-reflection terms S, E, B by running with one bounce and with edge shares zeroed. Verify full amplitude against the saved unmodified PO result before using this path. The observed maximum discrepancy was zero. Cancellation is 1 − |S + E + B|/(|S| + |E| + |B|). Bounce share is |B| over that denominator.
- Distance to the nearest fin plane is identically zero here. This feature has no information on this grid. Its effect away from the plane remains open.

| Held-out wing | Threshold | Hits | False alarms | Missed errors | Correct clears | Hit rate | False positive rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| VV | 0.17517 | 258 | 338 | 155 | 419 | 62.5% | 44.6% |
| HH | 0.37268 | 202 | 74 | 428 | 347 | 32.1% | 17.6% |

At 1 GHz, 90°/0° wing HH, PO −19.645 vs EFIE −10.796 dBsm (−8.849, 8.960 below peak, reference moved 0.072 dB). Cancellation 0.216 did not trigger. On VV the same look triggered with cancellation 0.203 and a +3.948 dB error. This test does not support treating a clear result as a pass.

[All features by model and depth](scores.csv) · [All held-out decisions including unscreened looks](outcomes.csv) · Run `bash PO_REVIEW_2/prior.sh R7` using the published R1 arrays. Analysis alone uses `python PO_REVIEW_2/R7/evaluate.py`.
