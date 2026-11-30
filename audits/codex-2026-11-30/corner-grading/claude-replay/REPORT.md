# Cross-check of Claude's archived results and exact reported input

The source for this comparison is Claude's commit f48a8b1dccf088156d163bde7b4b608da307e929, under audits/claude-2026-11-29/discretization-study. Our preregistration preceded reading the report and numerical rows. We used the independent geometry studies to test generality. The following audit of Claude's table is an analysis of his measurements.

- At 15 GHz and a complex-field target of 1e−4, the graded P3 ladder took 9.41 s and 476.0 MiB versus 245.01 s and 11,366.7 MiB for uniform P3. Those ratios are 26.0× in time and 23.9× in peak RSS. The uniform peak is 11.10 GiB. TE and TM errors were smaller by 8.48× and 8.98×, respectively. This is one wedge, a specified refinement policy, and one host. We did not repeat Claude's memory-limited Automatic wrapper experiment.
- Across 308 conductor and 180 outer-mode rows, every one of the 15 rows whose complex-field errors exceeded 1e−3 also exceeded 1e−3 on the held-out probe metric. Three more rows triggered the probe check without a field error above that threshold. Some inner traces can be wrong even when their radiated field is accurate. At 1e−4 the same numerical threshold on the two metrics missed 191 of 211 field discrepancies. The probe test is a detector of the large resonance failures in this archive. Its value is not a calibrated far-field error bound.
- The nodal fit counterexample had a fitted residual of 8.80e−8, field discrepancy 1.825 times peak, and held-out probe discrepancy 3.73. On the lossless reference comparisons from relative offsets 1e−8 to 1e−6, TE error times offset was 6.00e−11 for the outer and 1.67e−9 to 1.76e−9 for the core mode. These products compare plain to a repaired solve on one discretization. They do not measure the probability of encountering an inaccurate result on another geometry.
- For the original reported P1 input we used Claude's fixture generator and solve wrapper, with fresh bounded child processes and explicit CPU and RSS sampling. Assembly work continued under both fork and spawn. Some initial 14 s diagnostic limits also interrupted ordinary P2 under contention, so the short wall limit alone proves no defect. With a longer cap P2 completed on main at both frequencies. The proposed P1 fix completed the exact input under fork at 2.5 GHz and spawn at 15 GHz, with both numerical gates passing. Mesh certification was not requested. The independent P1 study identifies the specific nonconverging kernel estimator and verifies the proposed fix at the panel-block level.

From this directory, set CLAUDE_STUDY to a checkout of the study folder at the commit above. Set CHECKOUT and FIXED to separate baseline and patched GHOST paths. The numerical replay needs fixtures.py and methods.py from Claude's study. The data cross-check needs results/resonance/rows.json, results/outer/rows.json, results/width.json and results/jobs_summary.json.

```sh
python crosscheck.py "$CLAUDE_STUDY"
bash run.sh "$CLAUDE_STUDY" "$CHECKOUT"
bash confirm.sh "$CLAUDE_STUDY" "$CHECKOUT" "$FIXED"
```
