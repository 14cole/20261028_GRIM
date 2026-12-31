# R7 · A third full-wave grid for D at 7 GHz

**At 7 GHz all six frozen coupled trials stay within 3 dB of both the ordinary and W1 solutions on the third grid at every sampled look, including the weak HH direction where the earlier W1 comparison failed.**

[All scores and azimuth plots](tables.md) · [Method](method.md) · [All six control levels](ranges.csv.gz) · [Grid changes](levels.csv.gz) · [Frozen trials](trials.csv.gz) · [Costs](timing.csv)

Run `bash PO_REVIEW_19/R7/run.sh` in a disposable review checkout with at least 6.6 GB available for temporary matrices. To verify the saved results without new solves run `python -B PO_REVIEW_19/R7/check.py`. Codex built the independent quadrilateral control and the coupled trial outside GRIM. Their numerical agreement measures sensitivity. Absolute error remains unknown.

## Why add a third grid?

At 7 GHz the ordinary [R2](../R2) solution changed by more than 3 dB in 20 of 432 comparisons on the first refinement. This follow-up targets those changes. It uses the same 66 × 8 inch PEC body and four fins, D, with the first root at 12°. No geometry or weighting was tuned to a reference. The [R4 trial fields](../R4/D7.npz) are unchanged.

Use Q246 integration and all 96 azimuthal orders. The meridian count rises from 305 to 425 to 554. Fin cells in chord × span × thickness rise from 20 × 8 × 1 to 24 × 16 × 1 to 32 × 24 × 1. The third grid c has 59,520 physical quadrilaterals and 118,944 fluxes. All three retain one thickness cell and the same angular resolution. Take 0°–355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Include every weak return. Fourfold symmetry gives 108 distinct combinations.

## Where the levels move

Each grid step subtracts the earlier level. Depth is below the earlier peak for its elevation and polarization. Ordinary tests the surface equations alone. W1 also fits the interior field at 192 body sites at unit weight. Exclude 124 other body sites and 24 fin sites from every fit.

The ordinary grid change falls from a median 0.250 dB and maximum 5.852 dB on a → b to **0.068 and 0.523 dB** on b → c. All 20 steps over 3 dB clear the threshold and no new ones appear. The latest ordinary step stays within 0.5 dB except at 75°/−60° VV and its quarter turns. There the level goes from −32.657 to −32.134 dBsm (+0.523 dB, 12.287 down). The four ordinary and W1 levels on b and c span 0.591 dB there.

W1 lowers the median b → c change to 0.052 dB while raising the maximum to 0.588 dB. It clears the four ordinary exceptions at 0.5 dB and loses four elsewhere, at 50°/+60° VV and rotations. There W1 changes from −30.078 to −29.490 dBsm (+0.588 dB, 9.486 down). The range on b and c is 0.683 dB. No fit gains or loses any sample at 3 dB on this last refinement.

![Ordinary whole-conductor results and both successive grid steps](grid_plain.png)

At **20°/+60° HH**, the weakest ordinary level on c, a → b moved −41.734 to −47.586 dBsm (−5.852 dB, 15.460 down). The next step reaches **−47.806 dBsm** (−0.220 dB, 21.717 down from the b peak). At that look the bare hull goes from −50.199 to −50.415 dBsm and the connected minus bare field goes from −50.164 to −50.318 dBsm. These are complex components and their dB levels cannot be added.

The range at that look is 0.499 dB over the four ordinary and W1 controls on b and c. Adding a increases it to 6.193 dB. The b and c range rises to 0.852 dB when all five prescriptions are included. The reference depends on the numerical choices even at this finer resolution.

Across the ordinary b → c comparison, all 376 samples within 10 dB of peak and all eight more than 20 dB down move by at most 0.443 dB. The four steps over 0.5 dB are among the 48 samples between 10 and 20 dB down. No depth bin contains a step over 3 dB. The largest incremental step on b → c is +1.072 dB, at 65°/+60° VV, from −42.461 to −41.389 dBsm (18.820 down).

[W1](grid_w1.png) · [Weight ten](grid_w10.png) · [Bare body](grid_bare.png) · [Connected minus bare](grid_increment.png) · [By depth](steps_depth.csv)

## Did the old checks identify the changes?

The original four ordinary and W1 controls on a and b agree within 0.5 dB at 224/432 samples. Within those 224, the largest latest step is **0.2904 dB ordinary and 0.1831 dB W1**. All 224 also pass the four-control range test on b and c. Among them, 212 still pass when all six levels are included. Over all 432 samples, 420 pass on b and c alone and 212 pass on all three grids.

Using the earlier four-control range above 0.5 dB as a flag catches all four latest ordinary changes over 0.5 dB and raises **204 false alarms**. The earlier ordinary step above 0.5 dB catches the same four with 132 false alarms. The old W1 step catches all four later W1 changes with 112 false alarms. Because there are no b → c steps over 3 dB, this sample cannot establish detection at 3 dB.

A stable level can still conceal a change in the solution. On b → c, 144 ordinary root vectors change by over 10% in the common physical bins. All 144 levels stay within 0.5 dB. With W1 that root count falls to zero and the median root change falls from 6.51% to 2.52%. On c, W1 lowers held body RMS from 0.01542 to 0.00170 and held fin RMS from 0.02081 to 0.00567 while raising the scaled surface RMS from the numerical floor to 0.000223.

[Hits and false alarms](flags.csv) · [Prior close subset](steps_ab_close.csv) · [Last two grids close](steps_bc_close.csv) · [All six close](steps_abc_close.csv)

## Existing coupled trials

Subtract grid b or c from the same saved [T12 and G12](../R4/method.md) results, each with 13,104 triangles, 168 free fluxes across four roots and three choices of interior weight. Count errors strictly over 3 dB.

Against ordinary b and c, every trial has **zero misses**. Against W1 b, G12 W1 has four misses. All four fall inside 3 dB against W1 c, with no new misses for any trial.

The threshold crossing is at **20°/+60° HH** and its quarter turns. The frozen G12 W1 prediction stays at **−50.449 dBsm**. W1 b gives −47.427 dBsm (−3.022 dB error, 21.532 down). W1 c gives −47.926 dBsm (−2.523 dB error, 22.126 down). Against ordinary c the same prediction differs by −2.643 dB, 22.030 down. A 0.499 dB movement of the comparator changes the verdict here.

|Trial|Over 0.5 dB against ordinary b → c|Largest error against ordinary c, dB|Largest error against W1 c, dB|
|---|---:|---:|---:|
|[T12 ordinary](T12_plain_ref.png)|56 → 44|1.604|1.568|
|[T12 W1](T12_W1_ref.png)|56 → 24|1.721|1.594|
|[T12 weight ten](T12_strong_ref.png)|52 → 24|1.507|1.386|
|[G12 ordinary](G12_plain_ref.png)|84 → 68|1.879|1.948|
|[G12 W1](G12_W1_ref.png)|80 → 40|2.643|2.523|
|[G12 weight ten](G12_strong_ref.png)|80 → 44|2.417|2.296|

At fixed c, fitting reduces the number over 0.5 dB in both trial spaces. It can increase the worst discrepancy. G12 W1 raises it from 1.879 to 2.643 dB against ordinary c. On each trial 20 or 24 verdicts still depend on which of the six controls is chosen if a is included. None miss all six.

![Frozen G12 W1 against the W1 references on b and c](G12_W1_fit.png)

[By depth](trials_depth.csv) · [By W1 depth](trials_fit_depth.csv) · [By cut](trials_cuts.csv) · [All plots](tables.md)

## Cost and limits

Grid c took **239.3 CPU seconds**, 242.2 elapsed seconds, 2,412 MiB peak process RSS and 6.5124 GB of temporary matrix files. That adds 144.5 CPU seconds over b on this shared host. With disk-backed matrices its peak process RSS was 1,264 MiB below b. System file cache is separate. Given the reciprocal products the final fit stage took 0.079 CPU seconds and did not increase measured peak RSS. The setup overhead over an ordinary-only solve remains unmeasured. [Timing and residuals](timing.csv)

No additional coupled solve was needed. The archived D7 build and sweep together used 995.0 CPU seconds, 1,464.6 elapsed seconds and 4,848 MiB peak in R4.

Use b and c as the closer pair on this drawing and retain the full range for sensitivity. These comparisons cannot isolate which of meridian, chord or span resolution caused the large a → b changes. The shared circumference, tip thickness discretization, conductor model and quadrature still allow common error. The extra grid addresses this D7 case only. It supplies no independent measurement or basis for changing GRIM.
