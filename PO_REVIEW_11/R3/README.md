# R3 · The 10 GHz bare-hull phase discrepancy at neighboring frequencies

**Angular orders +9 and −9 contributed the largest complex mesh change at all 12 distinct oblique looks from 9.95 through 10.05 GHz, and the 657-interval mesh still missed a weak HH return by 7.837 dB at 10.05 GHz.**

[9.95 GHz curves](levels_9.95.png) · [10 GHz curves](levels_10.png) · [10.05 GHz curves](levels_10.05.png) · [Levels and signed errors](levels.csv.gz) · [By cut](cuts.csv) · [By depth](depth.csv) · [Summary](summary.csv) · [Resources and residuals](timing.csv)

Run `bash PO_REVIEW_11/R3/run.sh` in the review checkout to rebuild all 18 polygonal runs and rescore them against the saved smooth controls. For offline verification run `python -B PO_REVIEW_11/R3/check.py`. Codex built the independent quadrilateral solver and this test outside GRIM. The comparison uses the existing GHOST combined-field solver on [R2's smooth inputs](../R2) and [Round 9's central controls](../../PO_REVIEW_9/R5). There are no measurements.

## Frequency and geometry

This is the **bare** 96 × 8 inch perfectly conducting hull with the aft taper and tangent ogive. There are no fin or interface currents. All phases refer to the aft origin. The nose points along +z. Azimuth increases from +x toward +y at 0° through 355° by 5°, with −60°, 0° and +60° elevations from the waterline and VV and HH polarization. The 96-sided hull has a 3.75° symmetry period. The solver evaluates 0° through 85° and repeats the sector four times. All azimuths of the smooth control are identical. The 432 level samples at each frequency therefore represent just six smooth responses.

Grid B uses the [Round 9 graded electric field integral equation](../../PO_REVIEW_9/R1/AUDIT.md) with baseline Gauss orders 2/4/6 for far, near and singular interactions. H raises these to 3/5/8. All tests use drive order 4. The grid number is the meridian interval count. The 96 angular cells and every angular index remain in the calculation. Coordinates at each resolution are identical across frequency. The [solver](shell.py) now also saves the complex contribution from each angular order. Its sums at 10 GHz reproduce the four earlier bare results, including the body fields computed during the finned solves. The larger meshes place 32 and 40 intervals over the 152.4 mm root length instead of 20.

Use GHOST with nominal eight elements per wavelength throughout as the common smooth control. A second run uses 12 at 10 GHz and 10 at 9.95 and 10.05 GHz. The smooth mesher changes spacing with frequency. The control ranges measure sensitivity to that refinement. They cannot bound shared modeling error. The polygonal and smooth calculations differ in geometry, basis, integration and formulation.

Model minus smooth is the signed error in 10 log₁₀(4π |F|²) dBsm for amplitude F in meters. Phase error is the principal argument of their complex ratio. Count errors strictly above 3 dB in magnitude before rounding. All samples are 0 dB down on the corresponding smooth azimuth cut. The depth groups use the peak across all three elevations for that frequency and polarization.

## Three frequencies, fixed polygonal meshes

The smooth control pairs have 679 / 847 intervals at 9.95 GHz, 683 / 1,019 at 10 and 686 / 854 at 10.05. Maximum changes between the smooth controls are 0.0081 dB and 0.245°, 0.0286 dB and 0.335°, and 0.0044 dB and 0.457°, respectively. Switching control leaves every 3 dB count unchanged. The 10.05 GHz sample is a diagnostic just beyond the study band.

|Mesh|Panels / unknowns|Over 3 dB out of 432 at 9.95 / 10 / 10.05 GHz|Peak absolute error, dB|Peak phase error, degrees|Total CPU s / peak MiB|
|---|---:|---:|---:|---:|---:|
|B330|31,680 / 63,264|216 / 288 / 216|27.251|171.28|34.91 / 1,325|
|H330|31,680 / 63,264|144 / 288 / 288|40.268|172.06|93.98 / 1,325|
|B527|50,592 / 101,088|72 / 0 / 72|7.686|118.07|90.03 / 3,305|
|B657|63,072 / 126,048|0 / 0 / 72|7.837|19.14|146.24 / 5,110|

Costs sum the three fixed-frequency solves with one worker each. The main 12 relative solve residuals are below 2.4 × 10⁻¹³. The earlier 10 GHz fields agree within 2 × 10⁻¹⁵ m. Higher integration alone cost 59.07 more CPU seconds than B330 and gained 144 passes while losing 144. B527 gained 576 and B657 gained 648, both without losses versus B330. Moving B527 to B657 cost another 56.21 CPU seconds and 1,805 MiB. That gained 72 passes and lost none, yet absolute error worsened on 216 of 1,296 samples.

|Depth, dB|Samples|B330 misses|H330|B527|B657|
|---|---:|---:|---:|---:|---:|
|Under 10|432|0|0|0|0|
|40 to under 50|360|288|216|0|0|
|50 to under 60|288|216|288|0|0|
|60 to under 70|216|216|216|144|72|

At azimuth 0° and elevation +60° HH, each cell gives the level in dBsm followed by signed level and phase differences from the common control.

|GHz|GHOST dBsm|Depth / smooth range dB|B330|H330|B527|B657|
|---|---:|---:|---:|---:|---:|---:|
|9.95|−50.561|68.187 / 0.004|−23.767 (+26.794, +18.54°)|−27.142 (+23.419, −131.25°)|−42.875 (+7.686, −22.11°)|−48.584 (+1.977, −19.14°)|
|10|−47.022|64.672 / 0.004|−21.556 (+25.466, −8.50°)|−14.543 (+32.479, −172.06°)|−45.127 (+1.894, −50.71°)|−48.339 (−1.317, −9.32°)|
|10.05|−47.561|65.225 / 0.003|−20.310 (+27.251, −27.22°)|−7.294 (+40.268, −61.58°)|−43.959 (+3.602, −118.07°)|−55.398 (−7.837, −10.08°)|

The 10 GHz B527 result passes the level test with over 50° of phase error. The same mesh misses the level threshold on both neighboring frequencies. At 10.05 GHz the available refinement reduces the phase error by nearly 108° while more than doubling the absolute level error. This single weak response accounts for all 72 B657 misses.

## Which angular orders move?

[Order magnitudes](modes.png) · [Complex contributions](harmonics.csv.gz) · [Grid changes](attribution.csv) · [Local frequency probe](local.csv) · [Elevation sweep](sweep.png) · [Sweep data](sweep.csv) · [Changes by depth](shift_depth.csv)

At 0° azimuth add the complex fields of orders +m and −m before comparing meshes. Keep 0 and 48 once. The sum of all 49 groups gives the original field. Define a group's share as the magnitude of its complex change divided by the sum of those magnitudes across all groups. This avoids dividing by a nearly canceled total field. It measures numerical sensitivity and cannot be interpreted as scattered power. The plot shows orders through 16. The files retain all groups.

* **Order 9** contributed the largest complex change on all 12 distinct oblique samples from B330 to B657, with 67.2–83.2% of the summed changes in HH and 30.2–45.6% in VV. It also led all 12 B330 to H330 changes, and 11/12 B527 to B657 changes. The exception on the last step was 10.05 GHz, −60° VV. Order 1 shifted 1.273 mm there against order 9's 1.242 mm.
* The largest estimated 1-norm condition number was **never** on order 9 among the 12 main solves. For example at 10 GHz, B330 peaked near 61,376 at order 3, with 4,876 at order 9. H330 peaked near 309,440 at order 4, with 22,865 at order 9. At +60° HH the order 9 change was 70.310 mm for that integration change. A condition number measures possible linear sensitivity. The drive and receive directions also matter.

## A 1 MHz step

At 0° azimuth, compare 10 GHz to 9.999 and 10.001 GHz on the same 330-interval mesh. These are changes relative to each grid's own center frequency. With B330, none of the eight oblique changes exceeded 3 dB. Order 2 contributed the largest shift in VV and order 9 in HH. With H330, all four oblique changes exceeded 3 dB at 9.999 and two at 10.001. Order 9 led all eight. At +60° HH, H330 moved from −14.543 dBsm at 10 GHz, 32.241 dB down, to −11.015 (+3.528 dB) at 9.999 and −18.118 (−3.575 dB) at 10.001. There is no smooth reference at these two offsets. The different responses of B330 and H330 establish numerical sensitivity without separating it from the real frequency dependence.

## How localized is the effect?

At 10 GHz and 0° azimuth, I sampled elevation magnitudes 54° to 66° in half-degree steps on both sides, VV and HH. Saving the incident and received contributions at the original ±60° reproduced the corresponding main-run amplitudes order by order. For B330 to B527, the order 9 change peaked at 59.5° magnitude on all four cuts. It led 20 of 100 comparisons, all between 57.5° and 60.5° magnitude. Yet 83/100 levels moved by over 3 dB. Other orders matter away from this narrow neighborhood.

At +59.5° HH the B330 level was −19.589 dBsm, 4.682 dB below its peak across this sweep. B527 gave −46.149 dBsm, a shift of −26.560 dB and −138.23°. At −59.5° HH the shift was only −1.248 dB with a +121.49° phase change. These comparisons use no smooth reference. They test mesh dependence. In the [shift counts](shift_depth.csv) each diagnostic is scored at 0° azimuth once. Depth refers to the initial grid's maximum over the elevations in that diagnostic at the same polarization.

Use order 9 as a specific test of the ±60° discrepancy. The frequency and elevation checks alone cannot establish a physical resonance, prove the accuracy of a finned reference, or justify removing a harmonic from the solve.
