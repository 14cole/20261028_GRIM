# R7 · Can PO diagnose its own error?

**Cancellation was the strongest training signal for both polarizations, but on the held-out wing it missed 155 of 413 VV errors and 428 of 630 HH errors.** This is a diagnostic study only. No display or application changes.

Use the [R1 grids and reference](../R1/README.md), with [four-fin cuts](../R1/four_cuts.png), [two-wing cuts](../R1/wing_cuts.png), [per-look levels and differences](../R1/looks.csv) and [misses by depth](../R1/depth.csv). These are 1–3 GHz, elevation 0°, azimuths every 3°, 608 and 624 triangles, VV and HH. Codex's external cyclic EFIE used a fourfold increase in triangle count. A 0.5 dB mesh change screen reduces the data and cannot ensure physical accuracy. Miss means absolute PO error over 3 dB.

Use four fins only for choosing the feature and threshold. Search the 101 empirical percentiles of each feature for the maximum hit rate minus false positive rate, with strict greater than, selecting the higher threshold for a tie. Then freeze both and evaluate the two swept wings. These shapes share a body. This is a test of transfer to different attachments, without independent airframe validation.

- Mesh changes each fixed panel to the n=2 subdivision. Angle compares the next 3° bearing with wraparound. Frequency shifts the whole grid up 1%. Each feature uses absolute dB change.
- Extract complex surface, edge and later-reflection terms S, E, B by running with one bounce and with edge shares zeroed. Verify full amplitude against the saved unmodified PO result before using this path. The observed maximum discrepancy was zero. Cancellation is 1 − |S + E + B|/(|S| + |E| + |B|). Bounce share is |B| over that denominator.
- Distance to the nearest fin plane is identically zero here. This feature has no information on this grid. The [separate five-elevation test](#distance-to-a-fin-plane) varies this distance.

| Held-out wing | Threshold | Hits | False alarms | Missed errors | Correct clears | Hit rate | False positive rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| VV | 0.17517 | 258 | 338 | 155 | 419 | 62.5% | 44.6% |
| HH | 0.37268 | 202 | 74 | 428 | 347 | 32.1% | 17.6% |

At 1 GHz, 90°/0° wing HH, PO −19.645 vs EFIE −10.796 dBsm (−8.849, 8.960 below peak, reference moved 0.072 dB). Cancellation 0.216 did not trigger. On VV the same look triggered with cancellation 0.203 and a +3.948 dB error. This test does not support treating a clear result as a pass.

[All features by model and depth](scores.csv) · [All held-out decisions including unscreened looks](outcomes.csv) · Run `bash PO_REVIEW_2/prior.sh R7` using the published R1 arrays. Analysis alone uses `python PO_REVIEW_2/R7/evaluate.py`.

## Distance to a fin plane

**A rule that flags looks close to a fin plane failed even on the training body.** I tested two frequencies, 1 and 3 GHz, azimuths 0° to 348° by 12°, and elevations 0°, 2°, 5°, 8° and 10°. Both four-fin bodies have horizontal and vertical fin planes. For these, distance is the smaller of absolute elevation and arcsin(|cos(elevation) cos(azimuth)|). The swept wings have just the horizontal plane. This measures direction relative to the plane through the center of the panel.

I trained on the same four-fin model as above. The two test cases were the [R3 wing pair](../R3/README.md) and a separate body with straight fins, 0.80 m long and 86.4 mm in diameter, built by stretching the straight-fin fixture 25% along y and reducing both transverse dimensions by 10%. The four-fin inputs have 608 PO triangles each, the wing pair 624. The external Codex cyclic EFIE checks used 2,432 → 5,472 and 2,496 → 5,616 triangles respectively. These are finer than the first experiment. The 0.5 dB movement screen, strict 3 dB error threshold and definition of depth are unchanged. All PO calculations used the actual c7edff98 entry point, bare metal and default bounces.

Choose the distance cutoff with the largest hit rate minus false positive rate on the training case. Test all five sampled elevation values using ≤. The best was 10° in both polarizations. This flags every row and gives zero discrimination. Every tighter cutoff scored below zero on the training data. To show what a narrow test would do, here are the results at a fixed 2°.

| Held-out body | Pol | Hits | False alarms | Missed errors | Correct clears |
|---|---|---:|---:|---:|---:|
| Swept wing | VV | 48 | 72 | 82 | 98 |
| Swept wing | HH | 78 | 34 | 101 | 65 |
| Straight fins | VV | 44 | 76 | 87 | 74 |
| Straight fins | HH | 68 | 32 | 110 | 39 |

On the straight-fin case at 1 GHz, 48°/10° VV, PO gave −21.976 dBsm against −16.847, a difference of −5.129 dB at 15.574 dB below peak. Reference movement was 0.042 dB. This 10° look would be missed by every narrower cutoff. These tests do not cover viewing directions farther than 10° from the nearest plane.

[All five cutoffs by depth](distance.csv) · [Every look, with the selected alarm](elevations.csv) · [Training cuts](four_elevations.png) · [Wing cuts](wing_elevations.png) · [Straight-fin cuts](straight_elevations.png)

Run `bash PO_REVIEW_2/prior.sh R7-plane` using the archived R3 wing arrays. To repeat just the scoring and plots, run `python PO_REVIEW_2/R7/distance.py`.
