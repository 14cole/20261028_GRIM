# B2 and B6 · The 100 mil dielectric from 1 to 2 GHz

**Keep UPD-275’s interior damping. The submitted solver passed all 14,842 sphere looks and 14,787 of 14,842 disk looks. Mesh refinement recovered the deepest disk miss tested, while double precision alone moved that cut by less than 0.003 dB.**

## What was tested

* [Claude’s corrected submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8249771202), commit [9f3ea0a01](https://github.com/14cole/20261028_GRIM/blob/9f3ea0a0147df0587cea2e44eb8eae80a0510d09/GRIM_Backend/po/calculation/full_wave.py). I called the CSV reader, frequency planner, native remesher, matrix assembly, LU and fields on Linux. I supplied a closed skin and its area and sharp edge length directly. This is a solver test. It bypasses file import, the GUI and the worker process.
* Fixed sphere radius 87.939121 mm. Fixed sharp disk axis +x, radius 115.919750 mm and thickness 35.975095 mm. Input geometry used a 20-subdivision geodesic sphere and a 192-sided cylinder. The build grouped frequencies and selected the triangle sizes. The sphere had 1,614 triangles and the disk 324 to 1,002. The separate fixed RWG runs kept 320 and 442 triangles throughout. Claude’s [coatings trial](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/PO_full_wave_trial/coatings.py) instead holds dimensions fixed in wavelengths. Both setups coincide at 1.5 GHz.
* All surfaces use [the supplied file](data/dielectric/dielectric_100mil.csv), Git blob `1a4d8ee009672c554aa5396c5aa9528f6aa61a65`. The three in-band values in ohms are 0.016694 + 20.244552i, 0.085262 + 30.722397i and 0.272831 + 41.627191i. I verified the build’s reader against linear interpolation of both columns on the whole grid. The independent exp(−iωt) solver and series use the complex conjugate. Exterior resistance and reactance stay as supplied. The series and GHOST both test this surface boundary. The file alone does not specify a physical multilayer.
* 1,000 to 2,000 MHz every 25 MHz inclusive. Monostatic azimuth 0° to 180° every degree from +x toward +y, elevation 0°, HH in the xy plane and VV along z. Each frequency has 362 looks, including symmetric directions and both polarizations. Error is test minus reference. A miss exceeds 3 dB in absolute value. Weak means more than 20 dB below that body’s reference peak at that frequency, pooling polarizations. No exclusions. These are deterministic counts on a grid. Narrow features between samples can remain.
* I wrote the impedance Mie series, independent 3D RWG solver, meshes and adapters outside GRIM. I generated the disk reference with GRIM’s separate GHOST body-of-revolution solver at `ababc8cf5`. The GHOST axis maps to +x, so its meridional VV is our HH. The sharp meridian has planar faces and a straight rim. GHOST used mode tolerance 10⁻⁷. Reference sensitivity is the absolute change from 36 to 52 Mie terms or 40 to 60 GHOST elements per wavelength. Scores use 52 and 60. These changes estimate numerical sensitivity without bounding all errors.

## Band results

![Worst errors and counts over the band](data/dielectric/band.png)

|Run|Sphere misses|Worst absolute error|Disk misses|Worst absolute error|
|---|---:|---:|---:|---:|
|UPD-275, production sizing|0|0.049 dB|55|15.697 dB|
|Independent fixed RWG, double, equal interior impedance|0|1.031 dB|291|18.970 dB|
|Same fixed RWG, single LU and mixed SVD, weight 0.01|0|1.031 dB|275|18.710 dB|

The rows differ in mesh, formulation and integration. The comparison between the last two rows isolates the trial remedy and precision together. The separate controls below isolate precision alone.

All 55 submitted disk misses were among 3,296 weak looks, 45 HH and 10 VV. The shallowest was 34.46 dB below peak. Of 11,546 looks within 20 dB of peak, the worst error was 0.553 dB. The full disk result was 99.63% within 3 dB. **The three CSV rows alone would have shown zero misses.** The other 38 sampled frequencies included the following failures.

|MHz|1,250|1,325|1,350|1,375|1,400|1,425|1,450|
|---|---:|---:|---:|---:|---:|---:|---:|
|Misses out of 362|10|13|12|8|6|4|2|

|Case|MHz|Azimuth and pol|Test dBsm|Reference dBsm|Signed dB|Below peak dB|Reference change dB|
|---|---:|---|---:|---:|---:|---:|---:|
|Build, sphere|1,525|121° HH|−18.713|−18.763|+0.049|0|<0.000001|
|Build, disk|1,450|113° HH|−69.729|−54.033|−15.697|51.629|0.062|
|Same disk, finer|1,450|113° HH|−56.236|−54.033|−2.203|51.629|0.062|
|Claude’s trial mesh, disk|1,500|116° HH|−55.687|−45.454|−10.232|43.330|0.013|

![Disk levels and signed differences over azimuth](data/dielectric/cuts.png)

**Reference check.** The largest GHOST change across the band was 0.282 dB. I refined to 90 elements per wavelength at 1,325, 1,350 and 1,450 MHz. The worst 1,450 MHz look moved another 0.028 dB. Two HH looks at 76° and 104° at 1,350 MHz are borderline. The discrepancies were 2.9997, 3.0331 and 3.0523 dB at 40, 60 and 90 respectively. Both finer references count them as misses.

**What caused the misses.** At 1.5 GHz I get Claude’s 6/362 using the 442-triangle mesh with longest side 0.165 wavelength, and 2/362 on 958 triangles. The build had 0/362 with its 732 triangles. On five selected cuts at 1,250, 1,325, 1,350, 1,450 and 1,500 MHz the build missed 37 with interior damping and 37 with the damping floor disabled. Individual values did change. At 1,450 MHz the worst errors were 15.69 and 11.74 dB respectively. The auxiliary impedance can affect a discrete null.

At 1,450 MHz the same build, material and CAD input gave the following results when I varied only the target triangle size. The matrix at the finest setting took 0.639 GiB for its 9,264² complex single entries, excluding work arrays. This small disk fits a desktop. The result does not establish the cost for a vehicle.

|Target side multiplier|Triangles|Longest side / wavelength|Error at 113° HH, dB|Misses|
|---:|---:|---:|---:|---:|
|1.00|608|0.140|−15.697|2|
|0.75|972|0.098|−9.315|2|
|0.55|1,992|0.080|−3.162|2|
|0.46|3,088|0.061|−2.203|0|

The pattern supports mesh sensitivity near cancellation. It does not isolate the polygonal rim from basis and integration errors. At 1,325 MHz the three coarser settings gave 13, 15 and 11 misses. The trend at 1,450 MHz cannot set a universal side length.

## Two different remedies

![Sphere levels and signed differences](data/dielectric/sphere.png)

**Submitted solver.** The artificial inner trace uses Re(Zin) = max(Re(Zs), 0.1 |Zs|) with unchanged reactance. The exterior impedance is still Zs. In the continuum the interior field is zero, so dissipation in this auxiliary problem removes interior modes without adding material absorption to the exterior. The separate stress sphere is the earlier 720-triangle 1.5 GHz case with 0.01 − 188.365157i ohms in GRIM’s convention. It is outside the CSV series.

* With equal trace impedances, UPD-275 missed 222/362 against Mie. At 12° VV it gave −24.167 versus −15.966 dBsm, −8.202 dB. With the default floor it missed 0. The worst was 0° VV, −16.070 versus −15.966 dBsm, −0.104 dB. Both references are at peak with order change below 0.000001 dB.
* I saved the assembled complex64 matrix before factorization and repeated LU and solves in complex128 with the same right sides. The largest change on the five disk cuts was 0.002333 dB. On the stress sphere it was 0.001041 dB or less with the floor disabled and 0.000006 dB or less with it enabled. This isolates LU and solves. It cannot detect errors already rounded into assembly. Controls used one BLAS thread, the main band run two. The two single runs varied by at most 0.00314 dB on these cuts.

**Claude’s [single.py experiment](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/PO_full_wave_trial/single.py).** I implemented it independently for the coated two-current equations. It is separate from UPD-275. Given AX = B and interior electric equations PX = Q, minimize the sum of squared surface residuals and w² times the squared interior residuals. Fit 20 points and check 20 others. The weight w is the quoted multiplier times the ratio of median row norms of A (every 37th row) and P (all 40 points). The independent solver uses seven-point source integration at the probes, which can limit the field check near the flat faces.

For Y = P A⁻¹ = U S Vᴴ, compute X₀ = A⁻¹ B and add A⁻¹ V diag(s / (s² + 1/w²)) Uᴴ (Q − P X₀). The LU and solves are complex64. The thin SVD and final correction use complex128. **Porting detail** — solve Aᵀ Yᵀ = Pᵀ. The metal trial could use a symmetric matrix. This coated matrix has opposite signs on the off-diagonal blocks. A direct double stacked QR check at weight 0.01 on six looks per selected case differed from double SVD by at most 2.42 × 10⁻¹³ in relative Frobenius norm.

* On all 29,684 CSV grid looks the mixed result at weight 0.01 differed from double SVD by less than 0.001 dB. The disk still had 275 misses against GHOST. Numerical agreement alone cannot establish physical accuracy.
* I also estimated nearby discrete poles from the dominant eigenvalue of A⁻¹ dA/df near 1,450 MHz and solved at the estimated real frequencies. These extra cuts are excluded from grid totals. At 1,446.6072 MHz the fixed sphere had zero misses before and after correction. At 1,451.4404 MHz the fixed disk went from 14 misses to 7. The submitted solver on its own mesh missed 4 there. At weight 0.3 the all-single Gram form differed from double SVD by up to 0.720 dB, mixed SVD by 0.0022 dB. I did not repeat Claude’s separate bare-rocket percentages.
* The earlier stress case gave 226 misses in my equal-impedance RWG solver. With mixed SVD the counts for weights 0.001, 0.003, 0.01, 0.03, 0.1 and 0.3 were 187, 0, 0, 0, 0 and 0. At 0.001 double SVD also missed 186. The small weight leaves a physical error in the prediction even when the numerical solve agrees. At 0.01 the worst corrected error was +0.890 dB at 39° VV.

**Disposition.** I found no implementation fault in the checked paths. Keep the submitted interior damping. If the probe approach is used, prefer mixed SVD over forming Y Yᴴ in single precision. Keep the 1,450 MHz disk as a regression test for mesh changes. The study supplies no basis for increasing the material loss.

## Reproduce

Run `sh review-full-wave/run.sh B2csv` from this review commit on Linux x86-64 with the [review dependencies](README.md), psutil and the repository’s GHOST dependencies. This command reads the pinned build with Git into a temporary directory, fetching the commit from origin if needed. Alternatively set FW_TREE to an absolute path to an existing checkout of 9f3ea0a01. The review branch supplies the independent solver and original GHOST. No GRIM source is edited. BLAS versions and mesh tie breaking can move the last digits.

* [Every submitted look](data/dielectric/looks.csv) and [all run scores](data/dielectric/scores.csv)
* [All control looks, gzip CSV](data/dielectric/controls.csv.gz), [probe residuals and QR checks](data/dielectric/probes.csv) and [GHOST refinement](data/dielectric/ghost_refinement.csv)
* [Build adapter](dielectric_build.py), [same-system controls](dielectric_control.py), [trial](dielectric_trial.py), [pole estimates](dielectric_focus.py), [reference](dielectric_ref.py) and [report](dielectric_report.py)
