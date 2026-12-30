# R9 · Which integration change moved the bare hull?

**At 10 GHz, raising the far order alone moves +60° HH by +5.652 dB on the bare hull, while raising both close orders together moves it just +0.00166 dB at the original far order.**

[Level, difference and phase](combined.png) · [Close orders](close.png) · [Close-order shifts magnified](conditional.png) · [Condition and angular changes](orders.png)

Run `bash PO_REVIEW_12/R9/run.sh` from the review checkout for the four additional solves. Run `python -B PO_REVIEW_12/R9/verify.py` to verify all saved results without solving. The driver runs the new cases sequentially, using one thread and 2.38 GB of temporary storage. The reported times are per process from four concurrent single-thread runs under shared load.

## Controls

Use the same external quadrilateral electric-field solver as [R3](../R3) on the 96 × 8 inch PEC drawing A without fins. Codex built the solver, test cases and independent magnetic control outside GRIM. The reference is the [1,019-interval smooth GHOST combined-field calculation](../../PO_REVIEW_9/R5). Compare it with the [1,019-interval electric-field calculation](../../PO_REVIEW_11/R2) and the [1,320-node magnetic calculation](../../PO_REVIEW_11/R1). The three smooth answers span at most 0.146 dB and 0.443°. These are numerical checks. They provide no measured uncertainty or absolute error bound.

The 10 GHz mesh has 871 meridian intervals × 96 angular cells, 83,616 panels and 167,136 currents. The 68 aft intervals through 254 mm stay fixed. The nose points along +z. Azimuth runs from +x toward +y at 0°, 5°, …, 355°, with elevation −60°, 0° or +60° from the waterline, VV and HH. The smooth controls have six distinct responses. We check the sampled 15° periodicity of the polygon. Levels use 10 log₁₀(4π |F|²) dBsm for complex amplitude F in meters. Signed errors subtract smooth combined-field levels. Phase errors use the angle of the complex ratio. Depth uses the smooth peak over all elevations for the same polarization because each smooth azimuth cut is constant. A miss means absolute error strictly over 3 dB before rounding.

[Levels](levels.csv.gz) · [0° cuts](cuts.csv) · [Scores](summary.csv) · [Depth](depth.csv) · [Paired differences](pairs.csv.gz) · [Changes](changes.csv) · [Changes by depth](change_depth.csv) · [Resource use](timing.csv)

The three digits after Q are the nominal far, near and singular Gauss orders of the [enhanced kernel](../../PO_REVIEW_9/R1/enhanced.cpp). Far means that panel centers are separated by more than 1.2 times the sum of the panel radii. Inside that distance, ordinary self and shared-edge terms use the singular order. Ordinary vertex and disjoint pairs use the near order. Selected slender and polar cells get special treatment including an extra order. These tests isolate the three input settings. They do not subdivide the far group by distance. The drive and reciprocal observation keep order 4 throughout.

Q246 comes from [R3](../R3/frozen56.npz). The verification script checks its complex field and 49 paired angular contributions against [F871](../R2/n56.npz) to 10⁻¹² m. Q358 is the bare component extracted from [H871](../R6/order.npz) before coupling. The script checks the [R1](../R1/stream.py) and [R3](../R3/control.py) wall meshes and signed indices for exact equality. Q358 timing and memory in the CSV cover the full finned run. Other rows cover bare solves only.

## Changing one setting at a time

At 0° azimuth, +60° elevation and HH, the reference is −47.018 dBsm, 64.667 dB down, with a 0.146 dB smooth range. The condition estimate is for order 6, the worst of the 49 wall blocks in every case. The last column covers all samples.

|Rule and change from Q246|Level, dBsm|Error, dB|Change, dB|Condition|Bare CPU seconds|Misses|
|---|---:|---:|---:|---:|---:|---:|
|Q246, baseline F871|−47.87197|−0.85442|0|185,937|72.78|0/432|
|Q256, near|−47.87038|−0.85282|+0.00159|186,381|77.92|0/432|
|Q248, singular|−47.87191|−0.85435|+0.00007|185,926|79.46|0/432|
|Q258, both close orders|−47.87031|−0.85276|+0.00166|186,370|83.46|0/432|
|Q346, far|−42.22002|+4.79753|+5.65195|2,445,700|191.80|72/432|
|Q358, all three H871|−42.10579|+4.91177|+5.76618|2,505,064| |72/432|

The maximum absolute shifts from Q246 across all samples are 0.001594 dB for near alone, 0.000153 dB or less for singular alone and 0.001660 dB for both together. At far order 3, raising both close orders moves +60° HH another +0.11423 dB, 69 times their effect at far order 2. The two far-order changes Q246 → Q346 and Q258 → Q358 shift that level +5.652 and +5.765 dB respectively.

On the bare runs peak process memory stays within 1 MiB of 1,307 MiB, excluding filesystem cache. Near, singular and both together add 5.13, 6.68 and 10.68 CPU seconds to Q246. They increase absolute level error on 72, 288 and 72 samples respectively. None gain or lose a pass at 3 dB. Far alone adds 119.01 CPU seconds and increases absolute level error and complex discrepancy on 360/432 samples. It gains zero and loses 72 passes, as does changing all three settings. Only broadside HH improves for that far change.

Each rule has 0/144 misses at depths under 10 dB, 0/144 at 40 to under 50 dB and 0/72 at 50 to under 60 dB. The 60 to under 70 dB bin contains all 72 repeats of +60° HH. All 72 miss for Q346 and Q358, none for the four other rules. These counts hold for all three smooth controls. No other depth bins are populated.

## Which angular orders move?

[Angular changes](harmonics.csv.gz) · [Condition estimates and residuals](condition.csv) · [Complex contrasts](interaction.csv)

All changes below use 0° azimuth. Each entry is the magnitude of a **complex difference** in millimeters of scattering amplitude. Add positive and negative angular contributions before taking the magnitude. The rest column sums all pairs except ±6 together and includes the unpaired 0 and 48 terms. The largest changes in the bare response use different angular orders at broadside and off broadside.

|Elevation and polarization|Q246 → Q358 total, mm|±6, mm|Rest, mm|Largest order and shift, mm|
|---|---:|---:|---:|---:|
|−60° VV|1.450|1.438|0.048|±6, 1.438|
|−60° HH|0.195|0.350|0.270|±6, 0.350|
|0° VV|0.808|0.264|0.772|±18, 1.365|
|0° HH|39.353|0.252|39.101|±19, 51.258|
|+60° VV|3.503|3.543|0.132|±6, 3.543|
|+60° HH|1.090|0.949|0.179|±6, 0.949|

At +60° VV, the reference is −32.673 dBsm, 50.314 dB down, with a 0.026 dB smooth range. Q246 gives −32.879 dBsm (−0.206 dB) and Q358 gives −33.612 dBsm (−0.939 dB). Phase error grows from +10.484° to +43.259°. The ±6 complex mismatch with the smooth combined-field calculation rises from 0.769 to 4.097 mm. The remaining orders together change their mismatch only from 0.625 to 0.629 mm.

The condition numbers are 1-norm estimates from the factored wall blocks. Relative residuals use the right-hand sides included in each solve. H871 includes coupling right-hand sides as well as plane waves. All wall residuals stay below 3 × 10⁻¹². That checks the linear solves for the assembled matrices. It cannot bound the integration error in those matrices or prove a physical resonance.

## Does adding separate effects predict the change?

Write each Q as its complex field. The near and singular interaction at far order 2 is Q258 − Q256 − Q248 + Q246. At 0°/+60° VV its magnitude is 0.00000050 mm. The far and combined close interaction Q358 − Q346 − Q258 + Q246 is 0.12375 mm. The ±6 term alone is 0.12379 mm and the remaining orders combine to 0.00008 mm. The combined close change with far order 2 is only 0.00057 mm. At +60° HH the corresponding far and close interaction is 0.03241 mm.

Each matrix entry uses one integration rule selected by fixed panel geometry. The solved field depends on the inverse of the assembled matrix. This makes the response to an integration change depend on the other settings even when the panel groups are disjoint. The six runs cannot separate individual far-by-near, far-by-singular and three-way effects.

The far setting accounts for most of the large bare change in R6. Neither far order has a demonstrated convergence bound. This finding concerns the external bare reference only. It does not identify a GRIM defect, a production remedy or the source of error in the coupled finned return.
