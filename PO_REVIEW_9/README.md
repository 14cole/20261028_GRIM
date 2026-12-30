# PO Solver cross review 9

**At 3 and 5 GHz the denser coupled solver agreed within 3 dB with every whole-surface grid on all 1,692 screened samples of two fin designs. At 10 GHz only broadside passed on the original design.**

[Round 8](../PO_REVIEW_8) · [Application snapshot](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) · [Counts](aggregate.csv) · [Offline verification](verify.py)

## How much of the comparison is resolved?

The primary test uses six whole-surface solutions per sample on the 96 × 8 inch PEC rocket. The follow-up keeps the 3 GHz results and uses four finer solutions at 5 GHz. Results are counted once in each row. A sample qualifies if the numerical levels span at most 0.5 dB. A miss means a difference strictly over 3 dB from nominal whole-surface D, before rounding. All excluded cases and weak responses remain in the tables.

|Screen|Eligible / 1,728|PO misses|Tab GHOST option|Reduced coupled|Denser coupled|
|---|---:|---:|---:|---:|---:|
|Primary|1,380|586|464|0|0|
|With finer 5 GHz checks|1,692|796|632|0|0|

The finer check adds 312 comparisons. The denser coupled grid exceeds 0.5 dB versus D on 80 of 1,692 and the reduced grid on 144. Four screened samples on the second design cross 3 dB against one control on the reduced grid. Four excluded samples on the original design exceed 3 dB against all four fine controls. Each group repeats a single look under quarter turns. Results apply to these two designs on the same hull, with three sampled elevations. They do not establish a general 3 dB guarantee.

Codex built both the external coupled solver and the independent whole-surface reference outside GRIM. The new reference uses connected quadrilateral currents and all discrete angular harmonics without GHOST. The coupled solver uses triangles around the fin roots and GHOST operators on the round ends. These share the PEC boundary and electric field integral equation. The tab's **Solve the round body with GHOST** computes PO(whole) − PO(bare) + GHOST(bare) in the complex field. No measurements entered this round.

## Reports on issue 81

|Study|Evidence|Repeat from the review checkout|
|---|---|---|
|[R1 controls](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231170075)|[Checks against the sphere series and direct assembly](R1/AUDIT.md)|`bash PO_REVIEW_9/R1/audit.sh`|
|[R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231292673)|[Independent reference on the first full-size design](R1)|`bash PO_REVIEW_9/R1/run.sh`|
|[R1 refined](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231383468)|[First design, 5 GHz weak VV exception](R1/refined)|`bash PO_REVIEW_9/R1/refined/run.sh`|
|[R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231339215)|[Fixed-width strip sensitivity at 10 GHz](R2)|`bash PO_REVIEW_9/R2/run.sh`|
|[R2 follow-up](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231448128)|[Reversal of just the two strips](R2/strips)|`bash PO_REVIEW_9/R2/strips/run.sh`|
|[R2 wall and fins](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231633048)|[Separate effects of wall and fin diagonals](R2/wall)|`bash PO_REVIEW_9/R2/wall/run.sh`|
|[R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231387772)|[Calibration of phase and level on the bare hull](R3)|`bash PO_REVIEW_9/R3/run.sh`|
|[R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231497966)|[Independent reference on the second full-size design](R4)|`bash PO_REVIEW_9/R4/run.sh`|
|[R4 refined](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231670465)|[Second design, 5 GHz borderline result](R4/refined)|`bash PO_REVIEW_9/R4/refined/run.sh`|
|[R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231642883)|[Independent 10 GHz mesh and integration checks](R5)|`bash PO_REVIEW_9/R5/run.sh`|
|[R5 axial](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231777391)|[Bare-shell refinement to 151,392 currents](R5/axial)|`bash PO_REVIEW_9/R5/axial/run.sh`|
|[R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231722463)|[Paired changes and the two-grid decision rule](R6)|`bash PO_REVIEW_9/R6/run.sh`|

## Decisions

- Use the denser external solver as the numerical cross-check on these two 3 and 5 GHz examples. Keep the reduced version for faster trials. At 5 GHz the first design's 65°/−60° VV look merits a denser check. Adding a smooth bare correction helped there but introduced other errors on the second design.
- At 10 GHz, the 21 coupled controls and the five whole-surface grids both qualify 144 broadside samples and zero of 288 obliques. On one sequential reversal the outer strips moved zero oblique samples by over 3 dB, the inner wall 112 and the fin faces 184. The next mesh test should refine the fin faces while holding the wall and root fixed. Resolve the bare-shell phase before treating an oblique comparison as a reference.
- For the one full-size design pair, both coupled grids ranked 404/408 eligible single looks correctly at 5 GHz with the fine reference. At 30°/−60° HH both reversed a +0.257 dB change. Agreement between grids alone cannot certify the ordering of closely spaced levels.

## Verification and scope

Run `python -B PO_REVIEW_9/verify.py` to check the saved evidence, scripts, report links, plots referenced by the reports and [aggregate counts](aggregate.py) without recomputing fields. Use a checkout of `codex/po-review-9-f85f65c2` with the preceding review folders intact. The branch starts at [Round 8](https://github.com/14cole/20261028_GRIM/tree/f85f65c26969eaa1d13190a4ab645cfec67bcf62). All additions are under `PO_REVIEW_9/`. No GRIM code or submission branch changed.

The runners regenerate their own outputs and reuse the specific archives described in each report. They use Linux, Bash, Python 3.12, NumPy, SciPy, pandas, Matplotlib, a C++17 compiler and the existing project dependencies. The tab and GHOST runners read the pinned submission from Git in temporary space via the [archive helper](../PO_REVIEW_8/archive.sh). Timing is per single-worker process under shared load. Peak MiB is the process high-water mark. Azimuth increases from +x toward +y, elevation up from the waterline. The rocket nose points along +z. Each 432-sample frequency contains 108 distinct combinations for the ideal fourfold geometry.
