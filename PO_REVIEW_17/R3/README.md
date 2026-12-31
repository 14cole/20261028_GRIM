# R3 · Whole-vehicle controls 100 kHz either side of 10 GHz

**On the full taper, every whole-vehicle level stays within 0.487 dB of the 10 GHz result at both 100 kHz offsets, yet 52 of 432 root-current vectors move more than 10% from the low frequency to the high one.**

[−100 kHz](down.png) · [+100 kHz](up.png) · [Low to high](across.png) · [Earlier +28 kHz test](prior28.png) · [Q346 versus Q246 at 10 GHz](order.png) · [Method and file guide](method.md)

Run `bash PO_REVIEW_17/R3/run.sh` on the review checkout with Python, NumPy, SciPy, pandas, Matplotlib and g++ for C++17 on Linux. Verify all stored numerical tables without rebuilding using `python -B PO_REVIEW_17/R3/check.py`. Codex built the full connected quadrilateral references, the triangular comparison pattern and the analysis outside GRIM. This is a numerical control experiment. Nothing in GRIM changed.

## What the frequency step measures

Rebuild the entire electric field integral equation on drawing A, the original 96 × 8 inch PEC ogive with a 10 inch aft taper and four swept fins at 12° plus quarter turns. Keep the F871 mesh, with 871 body intervals, 96 circumferential cells, 32 × 16 × 1 fin cells, 87,840 quadrilaterals, 175,584 unknowns and 264 connected fin-root edges. Use Q246 integration. The nose points along +z. Azimuth goes from +x toward +y from 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Each row below includes all 432 samples, 108 distinct by symmetry. Use 9.9999, 10 and 10.0001 GHz. The upper point is a diagnostic just outside the requested band.

The ordinary solution tests the field on the metal. The second solution also penalizes nonzero electric field at 192 interior body sites with weight one. The comparison at each step uses the same prescription at both frequencies. Each signed difference is second minus first in dB. Depth is below the first return's peak at that elevation and polarization.

|Comparison|Ordinary median / max, dB|Weight 1 median / max, dB|Over 0.5 dB, ordinary → fitted|Over 3 dB, ordinary → fitted|
|---|---:|---:|---:|---:|
|10 GHz to −100 kHz|0.0151 / 0.487|0.00147 / 0.057|0 → 0|0 → 0|
|10 GHz to +100 kHz|0.0128 / 0.431|0.00144 / 0.057|0 → 0|0 → 0|
|−100 to +100 kHz|0.0279 / 0.918|0.00291 / 0.114|12 → 0|0 → 0|
|Earlier Q346, 10 GHz to +28 kHz|0.0121 / 0.398|0.00040 / 0.016|0 → 0|0 → 0|
|Q246 to Q346 at 10 GHz|0.1612 / 2.807|0.08506 / 1.030|40 → 24|0 → 0|

For the ordinary low-to-high step, the 372 samples less than 10 dB down move by at most 0.269 dB. Of the 60 samples 10 to 20 dB down, 12 exceed 0.5 dB. All are +60° VV, at azimuths 10°, 15° and 20° and their quarter turns. There are no deeper whole-vehicle returns in this comparison. The fitted counts by depth are 376 and 56, with zero over either threshold. No weak level was omitted.

* At **10°/+60° VV**, the ordinary result goes from **−39.385 to −38.467 dBsm** (+0.918 dB, starting 15.159 dB below the peak). The 10 GHz center is −38.898 dBsm, 14.698 dB down. The lower and upper shifts from that center are −0.487 and +0.431 dB. At the center the eight earlier numerical controls span **3.509 dB**. Switching from Q246 to Q346 there gives −36.091 dBsm (+2.807 dB).
* At **55°/−60° VV**, where [the T8 integration trial](../../PO_REVIEW_16/R6) moved 31.189 dB, the ordinary low and high controls give **−20.723 and −20.694 dBsm** (+0.029 dB, 1.365 dB down). The 10 GHz result is −20.713 dBsm, 1.376 dB down. The center controls span 0.254 dB.

[Every signed level and complex amplitude](levels.csv.gz) · [Counts by depth](depth.csv) · [Each cut](cuts.csv) · [Summary](summary.csv)

## What the interior equations change

[Lower frequency](fit_low.png) · [Center](fit_mid.png) · [Upper frequency](fit_high.png) · [Held interior sites](held.png) · [Residuals](residuals.csv)

Fitting both endpoints removes the 12 low-to-high changes over 0.5 dB. Hold the ordinary low-frequency comparator fixed and fit only the upper point, and this count **increases from 12 to 32**. Eight improve past the threshold and 28 fall outside it. The latter comparison changes both the equations and frequency. None of these trials gains or loses a 3 dB pass. The maximum complex amplitude change across the two endpoints increases slightly, from 1.885 to 1.946 mm, even when both ends are fitted.

At a fixed frequency the fitted level moves more than 0.5 dB in 24, 36 and 44 samples at the low, central and high frequencies. The largest change is at **15°/+60° HH** at 10.0001 GHz, from −41.353 to −39.478 dBsm (+1.875 dB, 18.383 dB down). The five prescriptions span 1.931 dB there. At this look the eight earlier 10 GHz controls span 2.092 dB.

For unit incident field the mean per-look component RMS at 124 unused body sites drops from 0.07053–0.07211 to 0.00825–0.00826 across the three frequencies. At 24 unused fin sites it drops from 0.12145–0.12453 to 0.02708. No individual look gets worse on either set of sites. The mean scaled residual of the surface equations rises from the unpenalized solve's numerical floor to about 0.00042. The mean relative change in the 264 root fluxes from adding the fit is 15.4–15.6%.

## Does the root change match the sensitive triangular solve?

![Magnitude of the root change and its split by quarter-turn symmetry](sectors.png)

Between low and high the ordinary median relative change in the 264 complex root fluxes is 4.43%, with a maximum of 17.34%. **44 of the 52** samples over 10% have a level change at most 0.5 dB. With weight one the median is 0.046% and the maximum 0.088%. The largest share of the ordinary squared change is in rotation sector 2, which reverses sign on a quarter turn. It accounts for 65.37% across the endpoints and 94.71% in the earlier Q346 +28 kHz comparison. The invariant sector accounts for 31.29% and 5.27%, respectively.

Freeze the leading root pattern of the [earlier integration change](../../PO_REVIEW_16/R6) in T8, the eight-group triangular approximation. Compare in 152 common coordinates on the junction. Fit on 54 alternating distinct incidence columns and test on the other 54. The absolute inner product between the two unit leading patterns for T8 and the ordinary low-to-high step is **0.0121**. The frozen vector leaves 99.83% relative root residual on held data. Even with 24 coarser coordinates the residual is 98.42%. In 152 coordinates a pattern trained directly on this frequency change leaves 64.57% root residual. Its squared complex projection with a fitted scalar leaves 99.68% relative complex field residual. A single T8-like response does not explain these changes. The comparison covers different current spaces and excitation phases, so it cannot establish the cause of the T8 sensitivity.

[Flux changes](root_changes.csv) · [Every root comparison](roots.csv.gz) · [Pattern test](patterns.csv) · [Complex interior sectors](probe_sectors.csv)

## An apparent component can change much more than the vehicle

For an ordinary solution define the increment as the connected complex return minus the filled body's return. It includes the changes in body currents and also inherits any error in the subtracted field. With Q246, low to high, the [bare](across_bare.png) and [increment](across_increment.png) maximum movements are 0.408 and 1.386 dB.

The [prior Q346 step](../../PO_REVIEW_15/R2) is more severe. At **5°/+60° VV**, the [bare return](prior28_bare.png) goes from −33.520 to −18.850 dBsm (+14.670 dB, at the cut peak). The [increment](prior28_increment.png) goes from −48.350 to −20.116 dBsm (+28.233 dB, 25.191 dB down). Yet their **complex changes** are 26.800 and 26.973 mm at a phase separation of 179.778°. The sum moves only 0.201 mm. The whole vehicle goes from −34.072 to −34.181 dBsm (−0.110 dB, 9.907 dB down). Subtraction alone cannot localize the physical source of a change.

Counts over 3 dB by depth below each component's own peak follow. Each row contains 432 samples. [Complex change and phase](parts.csv.gz)

|Comparison|0 to <10 dB down|10 to <20|20 to <30|Total|
|---|---:|---:|---:|---:|
|Q346 +28 kHz, bare|216|0|0|216|
|Q346 +28 kHz, increment|100|48|16|164|
|Q246 to Q346, [bare](order_bare.png)|72|0|0|72|
|Q246 to Q346, [increment](order_increment.png)|8|20|4|32|

## Interior changes over the 200 kHz span

The RMS **change in the complex field** over all distinct incidences, components and unused sites is 0.03581 on the body and 0.03619 in the fins for the ordinary solution. It falls to 0.000173 and 0.000172 with the body fit. These measure motion of the residual, which can be large even when its magnitude hardly varies. Sector 2 carries 93.34% of the squared change in the ordinary held body residual. Inside the fins the change divides more evenly, with 52.11% in sector 0 and 43.01% in sector 2.

Fit one spatial root pattern to each sector of the ordinary low-to-high change. Given the observed projection on that pattern, a linear fit to the sector 2 fin residual change leaves 2.90% relative residual on held incidence columns. The same test leaves 82.66% for sector 2 at the separate body sites. These associations depend on the probe locations and use the actual root changes of each held solution. [Probe comparison](probe_steps.csv) · [All test columns](probe_steps.csv.gz)

The difference between the midpoint of the two endpoint complex fields and the actual center field has RMS 0.02073 mm in the ordinary exterior solution. The half-difference between endpoints has RMS 0.53461 mm. Their ratio is 3.88%. In the fitted solution it is 0.0351%. The corresponding ratios for the root fluxes are 22.74% and 0.554%. [Midpoint calculation](midpoint.csv)

## Cost, checks and uncertainty

Three independent assemblies and solves used **949.4 CPU seconds** and **1,246.4 elapsed seconds** in series on shared Linux hardware with one BLAS thread, at most **1,959.1 MiB** peak RSS and **8.284 GB** of matrix files reused between runs. The 10 GHz replay took 308.4 CPU seconds and 323.6 elapsed seconds, with 1,958.7 MiB peak RSS. The earlier ordinary run took 218.5 CPU seconds and 236.3 elapsed seconds at 1,225.0 MiB. This is a historical difference of +89.9 CPU seconds, +87.3 elapsed seconds and +733.7 MiB. It prices all settings, interior diagnostics and root checks together, with different system loads. Compilation, postprocessing and archive writing are excluded. [Timings](timing.csv) · [Replay](replay.csv)

The 10 GHz replay reproduced the [saved center](../../PO_REVIEW_15/R5/standard.npz) with zero numerical difference in the checked arrays for all five prescriptions. The ordinary result agreed with the [earlier solve](../../PO_REVIEW_12/R2/n56.npz) within 1.32 × 10⁻¹⁴ m on the complex return and 6.45 × 10⁻¹⁴ in relative root norm. Over the three Q246 solves, the maximum estimated surface block condition number was below 194,358. The surface linear solve residual was below 2.01 × 10⁻¹³ and the independent compression test below 3.65 × 10⁻¹⁰ in relative norm.

These checks address algebra and repeatability. The [10 GHz span change](../../PO_REVIEW_15/R5) from 16 to 24 cells on A moved ordinary levels by up to 0.709 dB and fitted levels by up to 0.534 dB. The integration change here is larger. The eight-control range applies only at 10 GHz. No mesh pair was computed at either new endpoint. A true field can vary over this frequency interval. No measurement, absolute error bound or independent vehicle replication of this frequency test is available. Use both prescriptions as sensitivity controls. This experiment gives no basis for a production correction.
