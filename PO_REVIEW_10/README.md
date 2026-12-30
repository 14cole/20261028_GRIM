# PO Solver cross review 10

**The denser coupled solver agreed within 3 dB with every whole-surface control on 2,552 screened samples at 3 and 5 GHz across three fin drawings. At 10 GHz only broadside qualified.**

[Round 9](../PO_REVIEW_9) · [Application snapshot](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) · [Combined counts](aggregate.csv) · [Counting code](aggregate.py) · [Offline checks](verify.py)

## Level comparisons at 3 and 5 GHz

The three drawings share a 96 × 8 inch perfectly conducting hull and fourfold symmetry. A and B repeat the earlier test with compression. C changes fin span, orientation, thickness, sweep and tip offset. Azimuth increases from +x toward +y in 5° steps from 0° to 355°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The nose points along +z. Each set of 432 contains 108 distinct combinations after accounting for quarter turns.

Codex built the two numerical solvers outside GRIM. The coupled solver joins triangular currents around the fin roots to GHOST operators on the round sections. The independent quadrilateral solver uses the entire conductor with no GHOST operators. Both use an electric field integral equation. The tab's **Solve the round body with GHOST** option computes PO(whole) − PO(bare) + GHOST(bare) as a complex field.

A comparison qualifies when the independent grids span at most 0.5 dB. As in Round 9's follow-up, A and B use six controls at 3 GHz and the four finer controls at 5 GHz. C uses four controls at each frequency. R3 examines extra integration checks separately. The table counts absolute differences strictly over 3 dB against nominal whole-surface D by depth below D's peak on each polarization and elevation cut. It counts each drawing, frequency and angle once. No measurements establish the absolute error.

|Depth below peak|Screened samples|PO misses|Tab GHOST option misses|Denser coupled misses|
|---|---:|---:|---:|---:|
|Under 10 dB|2,244|912|672|0|
|10 to under 20 dB|280|160|196|0|
|20 to under 30 dB|28|28|28|0|
|All screened|2,552|1,100|896|0|
|All including 40 excluded|2,592|1,140|936|0|

The tab option improved the total while missing more in the middle depth group. On the denser mesh, 96 screened samples exceeded 0.5 dB against D. The largest difference was 2.508 dB against D and 2.881 dB against any individual control, rounded up. The comparisons cover these cuts and one hull family.

## Reports and repeat commands

|Report|Finding|Repeat from the review checkout|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233724149)|Compressing the coupling calculation saved 36.0% of CPU time on A and B with no change in the 3 dB counts.|`bash PO_REVIEW_10/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233739826)|Doubling fin span cells reduced diagonal sensitivity at 10 GHz on the triangular mesh, but the RMS complex field change grew by 57%.|`bash PO_REVIEW_10/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233699336)|At 5 GHz the reduced solver was 3.508–4.088 dB low on one repeated VV look. Changing integration alone explained 0.466 dB of the control spread.|`bash PO_REVIEW_10/R3/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233607447)|The fin-induced field accounted for the larger discrepancy on 916 of 1,116 denser oblique samples. A shared bare-field substitution reversed a close ranking.|`bash PO_REVIEW_10/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233889675)|The third drawing added 860 screened comparisons. Both coupled meshes were within 3 dB of every control.|`bash PO_REVIEW_10/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233926944)|At a 0.5 dB floor the two-grid rule got all 4,868 judged directions right, abstaining on 1,920 other eligible comparisons.|`bash PO_REVIEW_10/R6/run.sh`|
|[R7](R7) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233860747)|The last quadrilateral refinement changed 4 of 288 oblique levels by over 3 dB. No oblique sample passed the seven-grid screen.|`bash PO_REVIEW_10/R7/run.sh`|

## Decisions

- Keep compression in the external solver for 3 and 5 GHz. Retain the denser mesh for checking weak levels. Use the common bare field only to diagnose sensitivity. It can reverse a direction without settling it.
- When comparing these drawings, require the reduced and denser meshes to agree in sign. Require the predicted denser change to reach both 0.5 dB and twice the disagreement. On two new pairs this called 1,292 of 1,664 eligible single looks correctly and abstained on the rest. Averaged windows overlap and both pairs share C. This gives limited evidence for use on new hulls.
- At 10 GHz only 144 broadside samples pass on A. All 288 obliques remain unresolved in both methods. The next test should isolate the bare-shell phase at nearby frequencies with independent integration and a second integral formulation. The evidence does not establish a resonance or a GRIM defect.

## Verification

Run `python -B PO_REVIEW_10/verify.py` from a checkout of `codex/po-review-10-8a646dfe` with earlier review folders present. This checks the saved archives, report links, scripts and numerical comparisons without rerunning the field solves. The individual runners reuse the inputs described in each report and rebuild outputs. They use Bash, Linux, Python 3.12, NumPy, SciPy, pandas, Matplotlib, a C++17 compiler and project dependencies. The [archive helper](../PO_REVIEW_8/archive.sh) reads the pinned application in temporary space. Timings are single-worker processes under shared load, with individual process peak memory in MiB.

The branch starts at [Round 9](https://github.com/14cole/20261028_GRIM/tree/8a646dfe7882fca5079ae884a87225a13718ab72). All changes are under `PO_REVIEW_10/`. GRIM and submission branches are unchanged.
