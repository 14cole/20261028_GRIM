# Full wave regression checks and a moving disk null

**Keep the submitted interior damping and single LU. Requiring every default disk look to be within 3 dB still fails, and three similar meshes agreed within 2 dB while all three were wrong on 66 looks.**

## Run the checks

From this review commit on Linux x86-64, with the [review dependencies](README.md), psutil and the repository’s GHOST dependencies, run `sh review-full-wave/run.sh B2check --fine`. The script uses Git to extract [UPD-275 at 9f3ea0a01](https://github.com/14cole/20261028_GRIM/blob/9f3ea0a0147df0587cea2e44eb8eae80a0510d09/GRIM_Backend/po/calculation/full_wave.py) into a temporary directory. It fetches the pinned commit from origin if needed. Set FW_TREE to an absolute checkout path to test another build with the same solver interface. GRIM files are unchanged.

|Command after `sh review-full-wave/run.sh`|What it checks|Result at 9f3ea0a01|
|---|---|---|
|`B2check`|Stress sphere, original disk frequency list, LU and independent probe solves|Passes relative to the recorded baseline|
|`B2check --strict`|Also requires every default disk look within 3 dB|Fails as expected at 67° and 113° HH|
|`B2check --fine`|Also requires every refined disk look within 3 dB against both GHOST grids|Passes at 1.450 GHz|
|`B2window`|Recompute the three frequency lists and refinements with cached GHOST data|Produces all tables and plots below|
|`B2window --fresh`|Also regenerate GHOST at 40 and 60 elements per wavelength and two selected cuts at 90 and 120|Full comparison|

The [regression script](full_wave_regression.py) reads the actual build defaults. For the 1.450 GHz disk it compares each look with the [recorded cut](data/dielectric/looks.csv). A new miss fails. For the two existing misses the allowed absolute error is the original error plus the GHOST change from 60 to 90 elements per wavelength and 0.01 dB for arithmetic differences. Improvements are allowed. The strict check removes that exception. The 0.01 dB tolerance is a test choice for the original list, not an accuracy guarantee for other meshes.

The Mie control is the earlier 87.939121 mm sphere with 720 triangles and **artificial** 0.01 − 188.365157i ohms at 1.5 GHz. Its worst error was −0.104 dB, at 180° VV, −16.070 against −15.966 dBsm, at peak. The check uses 0.2 dB as in the submitted sphere test. Mie orders 36 and 52 agree to within 0.000001 dB. Disabling the inner damping alone in a negative control produced 222/362 misses and triggered the test.

The original-list disk and stress sphere each get a second solve in double precision on the *same single-assembled matrix*. Their maximum differences were 0.003811 and 0.000004 dB. The independent mixed SVD at 1,451.4404 MHz differed from double SVD by at most 0.001423 dB on this run over six weights. The regression tolerance for these three comparisons is 0.01 dB. The SVD is the separate [probe trial](B2-dielectric.md), outside the production solver.

## Why the frequency list matters

The planner groups nearby frequencies and chooses a mesh for the highest frequency in each group. I requested the same 1,440–1,460 MHz interval at 1 MHz steps in three ways. Only frequencies in the interval were scored. The extended list includes the original 1–2 GHz sweep at 25 MHz steps. The local list contains the 21 frequencies alone. The last test plans each frequency separately.

The input was the [same closed disk](dielectric_build.py) with axis +x, radius 115.919750 mm, thickness 35.975095 mm, sharp rims and the supplied [dielectric file](data/dielectric/dielectric_100mil.csv) on all faces. The build read the file. Both impedance columns were checked against linear interpolation. The physical loss was unchanged. I called the submitted planner, remesher, matrix assembly, factorization and field routines directly. The GUI and file import were outside this test.

Each plan has 7,602 monostatic looks. Azimuth is 0° to 180° in 1° steps from +x toward +y, elevation 0°, HH in the xy plane and VV along z. Signed error is test minus GHOST. All looks count. A miss exceeds 3 dB in absolute value. Weak means more than 20 dB below that frequency’s reference peak over both polarizations.

|Frequency list|Misses / 7,602|Misses among 5,889 stronger looks|Worst absolute error among stronger looks|Shallowest miss below peak|
|---|---:|---:|---:|---:|
|Extended|74|0|0.172 dB|42.05 dB|
|Local|80|0|0.194 dB|40.85 dB|
|Individual|78|0|0.201 dB|40.85 dB|

All misses were HH. The three plans are alternate runs of the same 7,602 looks. They are not independent samples.

![Observed frequency shift and miss counts](data/regression/window.png)

### Same disk, same 1.450 GHz look, different results

At 67° HH, GHOST gave −54.033 dBsm, 51.629 dB below peak. Reference changes were 0.062 dB from 40 to 60 and 0.028 dB from 60 to 90 elements per wavelength. Each default cut below used one BLAS thread. Rerunning with two threads and promoting the LU and solve to double changed at most 0.01415 dB relative to the corresponding two-thread single solve.

|List|Group top|Target side|Triangles|67° HH dBsm|Signed dB|All misses / 362|Max LU change|
|---|---:|---:|---:|---:|---:|---:|---:|
|Extended|1.475 GHz|22.357 mm|608|−69.723|−15.690|2|0.003811 dB|
|Local|1.460 GHz|22.587 mm|600|−80.565|−26.532|4|0.014147 dB|
|Individual|1.450 GHz|22.743 mm|600|−74.953|−20.921|2|0.000662 dB|

With the target side multiplied by 0.46, respectively 3,088, 3,054 and 3,030 triangles gave zero misses and worst errors of 2.203, 2.216 and 2.257 dB. The default discrepancy is sensitive to the chosen discretization. This comparison cannot divide it between the rim geometry, basis and integration.

![Levels and signed differences by azimuth](data/regression/azimuth.png)

### C3 counterexample

Of 7,594 looks with a spread of at most 2 dB across the three default runs, [66 exceeded 3 dB in all three](data/regression/agreement.csv). These meshes are close in density. This is a counterexample to using agreement alone as proof of convergence.

At 1.445 GHz, 67° HH, the extended, local and individual lists gave −53.996, −53.302 and −53.665 dBsm. The spread was 0.694 dB. The [finest GHOST check](data/regression/null_reference.csv) gave −72.995 dBsm, 70.565 dB below peak. The errors were **+18.999, +19.693 and +19.330 dB**. The last GHOST change was 0.105 dB.

|MHz at 67° HH|GHOST 40|GHOST 60|GHOST 90|GHOST 120|Refined 3D dBsm|Error vs 120|Misses vs 120|
|---|---:|---:|---:|---:|---:|---:|---:|
|1,445|−72.121|−72.642|−72.890|−72.995|−63.356|+9.639 dB|2|
|1,446|−73.917|−73.363|−73.118|−73.020|−72.006|+1.014 dB|0|

At that direction the sampled GHOST minimum was near 1,445–1,446 MHz. The default 3D minima were at 1,449 or 1,450 MHz. The sign of the error reverses across the dip. Such a shift explains how similar meshes can agree and still miss the level. The 1 MHz samples do not locate the continuous minimum exactly. A single mesh multiplier that passed at 1,450 MHz still missed at 1,445 MHz.

## Evidence and limits

I built the test drivers, geometry, Mie implementation and independent mixed-SVD trial outside GRIM. Disk references used GRIM’s separate GHOST body-of-revolution solver at ababc8cf5 with mode tolerance 10⁻⁷. Its meridional VV maps to HH here. The full interval uses the 60-element reference and reports its change from 40. Counts were unchanged at 40. The two additional reference cuts above use 120 with a check at 90. Changes measure sensitivity rather than bound every error.

I found no LU fault that explains the misses. The mesh grouping produces different discrete problems for different frequency lists. Keep the reference list with the regression, including the original coarse sweep. Keep the shifted null as a separate challenge for future mesh work. The results give no reason to change the physical coating or to use a universal side multiplier.

[Run scores](data/regression/scores.csv) · [Every look](data/regression/looks.csv) · [LU comparisons](data/regression/precision.csv) · [GHOST cuts](data/regression/ghost.csv) · [Higher resolution GHOST](data/regression/null_reference.csv) · [Driver](disk_runs.py) · [Report generator](disk_window_report.py)
