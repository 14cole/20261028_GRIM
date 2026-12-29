# T4 | How finely to sample a signature

See [the answer](report.md) and [the pre-run derivation](design.md).

![Step-size tradeoff and a rank failure](sampling.png)

From the pinned repository root with the review folder present and requirements installed, run

```sh
export PYTHONPATH="$PWD:$PWD/tools/GHOST" QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=review/plotting_codex_2/t4
.venv/bin/python "$D/sweep.py"
.venv/bin/python "$D/probe.py"
.venv/bin/python "$D/bounds.py"
.venv/bin/python "$D/figure.py"
```

## Reading the files

* `sweep.csv` covers 44 one-dimensional geometries at six steps. D is 1, 4 or 10 m. Angle sweeps center at broadside at 1, 10 or 18 GHz. Frequency sweeps start at 1 GHz. Independent random phases at band center make this ensemble invariant to a band shift. The width is W = 2, 8, 32 or 128 times the smallest local power fringe period (c/(2Df) radians or c/(2D) Hz). Omit angular widths above 180° or bands past 18 GHz. Width and step columns are in degrees or MHz. q = W/(looks − 1). This treats the axes separately. For coherent field interpolation, use twice the largest phase-center radius if larger than D.
* Per geometry generate 511 disks with 16 independent uniform-area isotropic points and independent uniform phases at interval center. Each amplitude is 1/4 in normalized field units. The same seed pairs targets across cells. Never combine counts as independent replicates across geometries. Statistics compare equally counted endpoint-inclusive samples with a uniform continuous sector. The reference integrates a piecewise linear **power** curve through ≥128 steps/period and ≥4096 total intervals, inverting its piecewise linear CDF for ranks. The dense max includes endpoints. Halving reference density changed results by at most 0.00149 dB. One-dimensional references are deterministic approximations.
* Every error is sampled minus reference in dB. `median_dB` is median signed error. p95 and max are over absolute errors on 256 held-out clouds, and thresholds count these same clouds. `radius95_dB` is the 244th of 255 sorted calibration absolute errors. Report sampled dB ± radius for a fresh exchangeable target. `covered_n` is out of 256. Coverage is marginal by statistic per cell. It does not apply jointly across statistics, after selecting the most favorable grid, or to another target population. `mean_Neff` uses var(P) = 1 − 1/16 from the random phase fourth moment, divided by the held-out variance of linear sample means. It estimates between-target precision for the mean only.
* `pairs.csv`, `pair_looks.csv` use a coherent pair of amplitudes 1 and −0.9 across 10 m, the null aligned at broadside or 10 GHz. Shift the entire 8-period sweep including both endpoints by 0 or half a step. The frequency reference is exact. For the angle reference and density test use 524289 direct samples. `density.csv` oversamples the middle quarter of one period around the null by the given factor, comparing equal counts to integrating linear power segments. `math_max_dB` is the largest discrepancy between GRIM and the independent sampled calculations across four statistics for that input. The large Monte Carlo uses that sampled formula, cross-checked on 12 representative actual cloud cuts plus 48 pair/density cuts. GRIM was not invoked for every cloud.
* `tool_looks.csv` compares processed data to the field at the exact output coordinate, 10 GHz, centered 10 m span. Includes a point at −5 m and pairs with second amplitude +0.9 (peak) and −0.9 (null) at +5 m. 64 looks centered on broadside. Regrid and Interp Az target all 63 midpoints, Decimate uses 4-look bins, Medianize has a closed width of 3 steps sliding one step. The script checks I/Q and power averages or medians directly and traces the unchanged Interp Az samples inside `form_isar` on the point case at 10 GHz in a 9.8–10.2 GHz band. Phase errors are wrapped in degrees and blank where unavailable. Phase near a cancellation is unstable. The file covers phase history before further image formation. `warning.csv` contains the separate two-input Regrid test with varying amplitude ratio.
* `bounds.csv` compares the diffuse-cloud interval to a conservative alternative. Use W=8, D=10 m, 10 GHz for azimuth. The pair challenge uses 256 independent uniform phase offsets and exact whole-period frequency truth. The rows give individual coverage and counts whose **entire analytic interval** fits within ±1 or ±3 dB of the sample statistic. A lower amplitude bound of zero means no useful lower dB limit (code uses −300 dB when counting).

## Conditional deterministic bound

Assume noiseless fixed complex amplitudes with an independently justified sum of magnitudes ≤ K, all centers inside a disk of radius D/2 about the phase center. In frequency use u = 2Df/c. A point's phase derivative in u has absolute value ≤ π and second derivative zero. In angle use u = Rθ with R = 2Df/c and θ in radians. The derivative is again bounded by π and the second derivative by π/R. Hence |E″| ≤ K(π² + π/R), taking R infinite for frequency. The linear interpolation error on a cell of length q is bounded by

    B = K (π² + π/R) q² / 8.

The scalar remainder applies to a projection onto the error direction, so the same constant holds in complex magnitude. This bounds absolute amplitude error, and therefore also RMS, any amplitude quantile, and max. Integrate the **complex** chord continuously. RMS uses the integral of a quadratic. For quantiles, intersect each cell with the quadratic sublevel set for a trial power and bisect on cumulative length. A chord's maximum is at an endpoint. For any resulting amplitude statistic A, the true level lies between 20 log10 max(0,A−B) and 20 log10(A+B), with a zero lower bound meaning −∞. Computing chord ranks takes 48 linear scans per rank here. The independent reference uses dense **power** intervals, not these complex chords.

K is 4 for the cloud and 1.9 for the pair. The observed peak alone supplies no upper bound on K. Without a support and amplitude budget, a user should avoid claiming this guarantee. Resonance, shadow changes, phase errors, noise and unknown paths all require further bounds. A large bound can be uninformative even when the sampled result is good.

## Cross-checks after the experiments

The guide (`GRIM_Backend/docs/README.md` lines 436–450, 853–864 and 1013–1031) describes a pooled sample population, backprojection's separate weighting and Regrid's phase-step estimate. `GRIM_Backend/tests/test_large_selections.py` lines 31–43 and 99–113 check the sample windows and reducer against NumPy. These are consistent with the sample calculations here. None supplies a bound on the unsampled target. The phase estimate describes loss from vector cancellation relative to interpolating magnitudes. It cannot include a physically stronger return between sampled magnitudes.
