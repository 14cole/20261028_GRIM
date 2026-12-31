# PO Solver cross review 18

**Fitting the interior electric field nearly eliminates 3 dB level misses against the ordinary numerical control on two fin drawings, but the two fitted spaces sometimes agree on the wrong design order.**

Codex built the two-way coupled solver and the independent whole-vehicle quadrilateral calculations outside GRIM. The trial lets currents on the fins drive the body and return to the fins. The tab’s GHOST option replaces the bare-body return and keeps the PO fin increment. The results here test the coupled calculation only. There is no implementation change in GRIM, comparison with measurements or absolute error bound in this round.

[Plan recorded before the vehicle fits](protocol.md) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Earlier diagnostics](../PO_REVIEW_17)

## Seven reports

|Report|Finding|Issue 81|
|---|---|---|
|[R1 · Interior fields](R1)|The operator includes all four rotation sectors, both ends and both junctions. Analytic and physical tests pass.|[R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243546192)|
|[R2 · Independent reference](R2)|On the new drawing the span refinement changes no level by 3 dB, but alters the root current vector on 220 of 432 samples by over 10% before the interior fit.|[R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243949531)|
|[R3 · Least squares](R3)|The reduced solution matches physical QR on the compact control. Changing the end constraints moves 52 levels by over 3 dB.|[R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243564231)|
|[R4 · Original fins](R4)|The weight-one fit clears all ordinary-reference T12 and G12 misses on drawing A. Both miss 12 samples against the fitted control.|[R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244053525)|
|[R5 · New fins](R5)|Without retuning on C, T12 clears all 240 ordinary misses and G12 clears 152 of 156. Each misses four center levels on the finer grid.|[R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244293932)|
|[R6 · Weight and site sensitivity](R6)|The fitted frequency response is smooth even where the levels are wrong. Extra fin sites spoil eight C G12 passes.|[R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244323914)|
|[R7 · Ranking](R7)|T12 and G12 each rank 288/296 qualified pairs correctly per frequency. Both reverse the change at 5°/+60° VV.|[R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244335769)|

## What changed in the calculation

Apply the same constraints to the same 13,104 band triangles on each drawing, keeping both round ends at 733 meridian intervals and orders through ±40. The ordinary coupled solution enforces the projected surface equations. W1 keeps the round-end equations exact in that discretization, but balances the band residuals against the total electric field at 192 sites inside the body. Test the result on other sites and on the exterior return. The [derivation](R4/method.md) includes the row scaling and the independent QR checks.

Use two 96 × 8 inch PEC vehicles with the same full aft taper and roots, changing the span, tip chord, offset and thickness together. Each frequency covers azimuth 0° through 355° by 5°, elevation −60°, 0° and +60°, VV and HH. The 432 samples include 108 distinct combinations and their quarter-turn copies. Three frequencies give 1,296 entries per space and drawing. Only the center has the extra span grid. The upper point is a diagnostic just above 10 GHz.

## What passed and what remains open

Each count below compares a signed level error with ±3 dB, using all 1,296 entries. T12 uses an ordinary diagonal current basis. G12 admits two charge slopes. The independent controls solve the whole surface on 87,840 quadrilaterals. Each reference has its own ordinary and interior-fitted solutions.

|Drawing and basis|Ordinary-control misses, plain → W1|Gains / losses|W1 misses against fitted control|W1 misses against refined ordinary control at 10 GHz, out of 432|
|---|---:|---:|---:|---:|
|A T12|260 → 0|260 / 0|12|0|
|A G12|184 → 0|184 / 0|12|0|
|C T12|240 → 0|240 / 0|0|4|
|C G12|156 → 4|152 / 0|12|4|

[All A cuts](R4/results.md) · [All C cuts](R5/results.md) · [Independent reference sensitivity](R2) · [Isolated solve costs](R5/isolated.csv)

At 10 GHz and 40°/−60° HH on A, T12 moves from −3.971 to −22.927 dBsm against −22.817 (+18.846 to −0.109 dB, 1.461 below peak). Across five reference prescriptions the range is 0.248 dB. The improvement also holds on the new C drawing at that direction, where T12 goes from +13.787 to −0.036 dB error.

![A at 10 GHz before and after the fit](R4/center_T12.png)

Individual passes do not guarantee a useful design difference. At 15°/+60° VV the reference changes from −38.418 to −42.824 dBsm. The two T12 W1 level errors are −2.528 and +2.662 dB. Subtraction gives a +5.190 dB error in the change. At 5°/+60° VV both fitted spaces reverse the ordinary −0.933 dB change. All 16 center controls give a negative sign. The same wrong prediction survives a 0.5 dB agreement test on both drawings at all three frequencies.

![Design changes and errors at 10 GHz](R7/center_G12.png)

The 296 qualifying samples use two independent-reference grids at 10 GHz. Require both changes to have the same sign, each exceeding 0.5 dB in magnitude, with each drawing moving by at most 0.5 dB between grids. On all 432 samples the sign is correct on 420 per fitted space per frequency. Quarter turns and neighboring frequencies give related observations. These rates describe this test only.

At 10 GHz on C the shared build took 1,100.6 CPU seconds, including 44.7 for the observations, and peaked at 5,396 MiB. In fresh solve processes, fitting adds 2.45 CPU seconds and 58 MiB to T12 and 3.30 seconds and 54 MiB to G12. The fitted system changes the approximation of the boundary conditions. No GRIM code defect was demonstrated.

## Next checks

1. Keep W1 T12 and G12 separate. Test them alongside weight ten on a new hull and off the narrow 10 GHz frequency interval. Freeze weights, sites and row scaling before computing independent controls.
2. Resolve the 5°, 15° and 85°/+60° VV reversals and the 15°/+60° HH reference split. Refine the independent body, fin chord and thickness as well as span, and compare the complex fields for both drawings before subtracting levels.
3. Repeat the design test with smaller, single-parameter fin changes. Score wrong signs separately from changes outside ±3 dB. Until the shared reversal is resolved, do not use agreement between the fitted spaces to certify a ranking.

## Reproduction

On `codex/po-review-18-f7676a6d` use `python -B PO_REVIEW_18/verify.py` to audit the stored results, labels, geometry, decisions, links, plots and archives. The check works from an export of the review folders without GRIM. It requires Python, NumPy, SciPy, pandas, Matplotlib, Pillow and Bash. Use normal Python assertions.

Each report has one `run.sh` command for regeneration. Run from a disposable Git checkout with the earlier review data and a C++17 compiler on Linux. The shared preparation scripts use Git, patch and pinned kernels. Run R1 through R7 in numerical order. R2 generates drawing C controls. R4 and R5 build the vehicle archives. R6 and R7 analyze them. R2 uses up to 11.108 GB of matrix scratch. Run serially if memory or disk is tight. Timings use one thread per solve on shared hardware. The outputs contain measured timings and will differ across runs.

The review starts at [Round 17](https://github.com/14cole/20261028_GRIM/commit/f7676a6d89ab3640cccd1c25feb755f74f66fa04). Changes are confined to this review directory.
