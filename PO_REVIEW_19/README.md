# PO Solver cross review 19

**Check the predicted difference between two drawings directly. Even two individually accurate levels can put the drawings in the wrong order.**

Codex built the two-way coupled calculation and the independent whole-surface quadrilateral controls outside GRIM. In the trial, currents on the fin belt and the round ends drive one another. The tab's GHOST option replaces the bare-body return and keeps the PO fin increment. This round tests the external coupled calculation. No GRIM code changed. These are numerical controls without an absolute uncertainty bound or calibration against measurements.

[Plan recorded before the new fits](protocol.md) · [Additional 7 GHz check](followup.md) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Round 18](../PO_REVIEW_18)

## Results

|Report|Key finding|Issue 81|
|---|---|---|
|[R1 · 10 GHz independent refinement](R1)|The 192-cell circumference changes the 5°/+60° VV order. Span refinement alone missed 100 of 108 ordinary shifts over 0.5 dB.|[R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245235896)|
|[R2 · Controls on the shorter hull](R2)|The first refinement changes 20/432 ordinary entries by over 3 dB at 7 GHz and none at 3 or 5 GHz.|[R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245209057)|
|[R3 · Recheck the 10 GHz predictions](R3)|Both W1 spaces pass every ordinary Q192 level. T12 reverses the 15°/+60° VV change and G12 reverses 85°/+60° VV.|[R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245243334)|
|[R4 · Coupled calculation on D](R4)|W1 leaves eight misses per basis at 3 GHz and zero at 5 and 7 GHz against ordinary grid b.|[R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245295697)|
|[R5 · Can agreement predict errors?](R5)|Using both bases at both weights catches eight failures at a 0.5 dB limit with 44 false alarms. Those failures represent two distinct directions.|[R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245451139)|
|[R6 · Ranking at 5 GHz](R6)|All six settings get the sign and the 3 dB change test right on 200 qualified comparisons, including their quarter turns.|[R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245480623)|
|[R7 · Third control at 7 GHz](R7)|The largest ordinary grid step falls to 0.523 dB. All six frozen trials pass every look against both new controls.|[R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245412265)|

## What to use from these tests

* **Keep W1 for research comparisons.** On the long 10 GHz drawings it clears 336 T12 and 72 G12 level misses against the new ordinary control. On the shorter hull it improves several junction and interior checks, with no gain in the main 3 dB count. Raising the weight improves some directions and worsens others.
* **Keep the reference choice visible.** The 10 GHz change at 5°/+60° VV spans −1.233 to +0.153 dB. That overturns the earlier conclusion that both fitted spaces ranked the drawings incorrectly there. At 15°/+60° VV all 36 controls still put C below A. T12 W1 puts it above A even though each individual level passes.
* **Distinguish a close ranking from a consequential error.** On the new 5 GHz drawing each W1 calculation gives the correct sign in 1,292/1,296 single-look comparisons against the ordinary finer reference. Only 780 have a consistent sign when each design can use any of four controls. A trial-only rule requiring both W1 changes beyond ±0.5 dB in the same direction and agreement within 0.5 dB on each design keeps 256. It includes 196 of the 200 qualified cases. The two finer prescriptions agree with all 256 orders, while all 16 controls agree in only 224. These results do not establish a universal cutoff.
* **Treat the third grid as a follow-up.** At 7 GHz the G12 W1 error at 20°/+60° HH changes from −3.022 to −2.523 dB against the two finer fitted controls. The prediction stays at −50.449 dBsm. The shared circumference and thickness resolution remain untested on this hull.

## Next tests

1. At 3 GHz resolve the two weak VV groups at 40° and 75° on the −60° cut. Independently change the circumference and thickness grids, then refine the triangular belt while holding the round ends fixed. Compare the complex total, bare hull and connected increment at the same directions.
2. At 10 GHz retain the two thickness cells and increase span resolution on Q192. Vary the hull separately. Retest the 5°, 15° and 85° VV and 15° HH comparisons without changing the trial weights.
3. Repeat the single-dimension ranking and the four-prediction test on unrelated hulls with more distinct weak returns. Score the original rules before selecting any new cutoffs. The present samples are too concentrated to justify a production change.

## Comparison rules

Use four fins on closed PEC hulls. The original 96 × 8 inch drawings A and C at 10 GHz change several fin dimensions together. The new 66 × 8 inch drawing D has a shorter cylinder and ogive. At 5 GHz change span by +2.117 mm on S, tangential tip offset by +1.058 mm on O or the forward tip coordinate by +2.117 mm on K. Both sets share the 10 inch taper and root locations.

Use 0° through 355° by 5° from +x toward +y in azimuth, elevations −60°, 0°, +60° from the waterline and VV and HH. Every drawing and frequency has 432 entries including the quarter-turn repeats of 108 distinct combinations. Keep every weak level. Depth uses the peak for that drawing, elevation and polarization on the control identified in each report. A miss exceeds 3 dB in absolute value. A positive error means a larger return or a more positive change than the stated control. Wrong order is a separate test.

T12 and G12 share 13,104 belt triangles, 168 free root fluxes and orders −40 to +40 on the round ends. G12 allows two charge slopes. The ordinary solution enforces the projected surface equations. The interior fits balance the scaled belt equations against zero electric field at 192 body sites at weight one or ten. They preserve the end equations. Evaluate 124 other body and 24 fin sites separately. The quadrilateral controls have their own ordinary and fitted versions. Their grid, weights and angular representation are specified in each report.

## Reproduce

On `codex/po-review-19-539abd95` run `python -B PO_REVIEW_19/verify.py` to check the stored results and agreement between reports. Each report supplies a separate one-command rebuild in a disposable checkout. Use Bash, Git, a C++17 compiler and a Python environment with NumPy, SciPy, pandas, Matplotlib and Pillow. The runs used Linux, g++ 14.2, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3, Matplotlib 3.10.8 and Pillow 13.0. The build helper can fetch the pinned earlier review kernels if they are absent from local history.

For a full rebuild run R1, R2, R3, R4, R5, R6 and R7 in order. R3 reuses the archived 10 GHz trial solutions from Round 18. The largest scratch requirement is in R1. Allow 12 GB of temporary space in addition to the checkout when running serially. The calculations used one BLAS thread per process on a shared host. CPU times exclude scheduling delays. Elapsed times include pauses to keep concurrent memory use within the host limit. The supplied scripts run cases sequentially.
