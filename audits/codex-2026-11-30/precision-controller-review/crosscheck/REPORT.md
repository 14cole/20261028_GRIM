# Independent archive and witness cross-checks

`rescore.py` reads Claude’s pinned records and complete sweep field blob at `f769ec3136750c51ef33e70802bc67f53a34be46` plus the corresponding reference bundles. The archive verified as Git blob `f8cf7eb7ea82ed18e7762bbf3b92f9cca46591be`. Across 576 attempts (96 per route per target), 692 published channel arrays were available. We matched each monostatic angle by value, recomputed the two normalized field discrepancies and used the quoted per-channel reference spreads when classifying. Every outcome and field error reproduced. Git history confirms the preregistration at `9aa8dec` precedes the final review.

The sweep alone had 82/96 correct P3 publications at `1e-3` and 47/96 at `1e-4`. The others refused. Fine P2 returned seven out-of-target fields and three undecided publications at `1e-4`. Across the four P3 data sets the count is 192 + 20 + 13 + 5 = **230 attempts, 160 publications, 70 refusals**. The 240 printed in the report’s opening table is an arithmetic error. Jobs at two targets can publish identical fields; attempted settings are not statistically independent geometries. Reference provenance also matters. The mixed-body reference in the preceding discretization study is calibrated with independent meshes and an identity check on a simpler material case. It has one field-solver implementation on the actual mixed body.

On the sweep the highest single-channel error/change ratios for S/A/B were 1.960 / 1.846 / 1.208. This differs from taking the worst channel error divided by the worst change if those occur in different channels. A maximum-complex-only `0.8t` guard would have refused one additional originally correct P3 field at `1e-3` and seven at `1e-4`. The median over matched fresh jobs was 1.70× elapsed time and 1.17× process peak RSS for P2/P3 versus the shipping path. `rescore.json` gives every affected row. Reference disagreement is empirical and does not imply a mathematical continuum bound.

## Uninstrumented replay at 4.4 GHz

After the gap study identified a candidate-policy failure, `replay.py` used the ordinary public certified entry on a pristine copy of the research controller. It writes native `.grim` files and never replaces a solver or comparator. Three fresh jobs used nominal `1e-3`, the maximum-complex-only `0.8t` guard, and separately **all six limits multiplied by 0.8**. Each published after P2 and P3 on the same 146 panels. All three exports have bit-identical 180-angle TE/TM fields. The TE discrepancy was `1.273472e-3` versus the independent Nyström field and `1.272922e-3` versus a refined degree-three Galerkin field. The TM discrepancy was `2.075e-5` or smaller. See `../gap/verify_witness.py` for the two-code refinement evidence, and `independent_replay.json` for native export scores and costs. This replay verifies the claimed precision failure with the strongest reading of the 0.8 recommendation.

```bash
python rescore.py > rescore.json
for mode in original max80 all80; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python replay.py "$CAND" "$mode"
done
python verify_replay.py > independent_replay.json
```
