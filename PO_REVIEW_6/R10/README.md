# R10 · Complete coated-fin workload and a whole-rocket control

**The compiled phase integral saved 0.387 CPU minutes across six coated-fin runs, with zero VV or HH changes above 0.000001 dB and a single VH shift above 3 dB at a symmetry null.**

[Timed jobs, original](fins_original.csv) · [Timed jobs, compiled](fins_native.csv) · [Whole rocket, original](vehicles_original.csv) · [Whole rocket, compiled](vehicles_native.csv) · [Costs](costs.csv) · [Every case](summary.csv) · [Depth counts](depth.csv) · [Selected azimuth cuts](azimuth.csv) · [All shifts above 0.000001 dB](shifts.csv) · [All changes over 3 dB](misses.csv)

## Two workloads

Codex built the [timing and equivalence harness](study.py) outside GRIM. Each revision runs the unchanged public estimator from a Git archive. The original is the [1c7f5215 parent](https://github.com/14cole/20261028_GRIM/tree/1c7f521534e6c12855319d259b890310b74055d9) immediately before the phase change. The compiled path is [596312f7](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03) with its shipped Linux library available. Both use the same automatic bounces. The expected numerical change is zero. There is no independent physical reference in this timing experiment. The absolute RCS uncertainty is unknown.

1. **Full grid.** Repeat the [Round 2 R12 fin study](../../PO_REVIEW_2/R12) using the same convex, isolated 12-triangle solids. Each fin has span 105 mm, root chord 180 mm and thickness 5 mm. The rectangular fin retains that chord at its tip. The tapered and swept fins have 99 mm tip chords, and the swept tip center is shifted by −45 mm along y. Use 360 azimuths, 0° through 359° by 1°, elevations 0°, 10°, 20° and 30°, and 50 equally spaced frequencies from 1 through 10 GHz. Each fin gets the shipped magnetic and dielectric 100 mil coatings in separate solves. The study has 432,000 angle-frequency samples with three complex amplitudes apiece, VV, HH and VH. The estimator flags a small electrical size at 1 GHz.
2. **Whole-vehicle control.** Use the 3,664-triangle shipped rocket with a 60-inch length and 6-inch body diameter, writing the full exterior to STL. The three drawings retain the same body, roots and blade count. The four fin tips shift forward by 2 inches, remain standard, or shift aft by 1 inch. The displacement grows linearly from zero at the root chord to the specified offset at a projected radius of 9 inches. Both coatings cover the entire exterior in separate solves. Use 12 azimuths from 7° through 337° by 30°, the same four elevations and frequencies at zero-based indexes 0, 11, 23, 37 and 49 of the full grid. This adds 1,440 angle-frequency samples including shadowing and multiple reflections. It is a separate, smaller workload. No full-grid vehicle timing is extrapolated.

All angles use +x as 0°, +y as 90° and elevation up from the waterline. Each method runs as one fresh process per workload. The timer covers all six calls from reading STL and coating data through writing and reopening the six GRIM files and reading their complex fields. Imports, input creation, numerical comparisons and archiving the study are excluded from both methods. Each run uses one PO worker and one BLAS thread on a shared four-core Linux guest. RSS includes the arrays kept for comparison. Elapsed time includes contention, which varied appreciably during the sequence. A single timing per method cannot give a reliable confidence interval.

## Cost

| Six calls | Original CPU min | Compiled CPU min | CPU min saved | Original / compiled elapsed min | Original / compiled peak MiB |
|---|---:|---:|---:|---:|---:|
| 432,000 fin samples | 1.307 | 0.921 | 0.387 | 3.844 / 1.367 | 170.6 / 170.8 |
| 1,440 vehicle samples | 0.417 | 0.389 | 0.028 | 0.433 / 0.392 | 229.1 / 230.9 |

The full study consumed 29.6% less CPU time, with all six calls faster by 2.43 to 5.04 CPU seconds. The 2.48-minute elapsed reduction also reflects changing machine load. The original process received only 34% of a core on average, while the compiled process received 67%. The smaller whole-vehicle sample used 6.6% less CPU time overall, with all the saving concentrated in the first two calls. The last four were 0.01–0.67 CPU seconds slower apiece. Use caution in applying these savings to a complete coated vehicle. Coating evaluation and ray tracing continue to consume time in both revisions.

## Numerical comparison

Of 1,296,000 stored complex amplitudes on the full grid, 1,107,873 changed in at least one bit. The largest absolute field difference was 2.26 × 10⁻¹⁷ m or less. The largest changes in VV and HH were 1.75 × 10⁻¹² dB and 4.98 × 10⁻¹³ dB or less, respectively. All 864,000 co-polar comparisons remained inside 3 dB. The original and compiled paths both returned the same 600 exact zeros in VH.

The 300 changes above 0.000001 dB all occurred on the tapered fin at 0° azimuth, 10°, 20° and 30° elevation, in VH. This geometry and uniform coating are symmetric under y → −y. At 0° the propagation direction lies in that mirror plane. One polarization reverses under reflection while the other remains unchanged, so the cross-polar field must vanish. The numerical residuals were all below −337 dBsm in the original run. Their largest absolute field change was below 3.69 × 10⁻²⁰ m. Relative dB differences at an exact physical null are not a meaningful accuracy measure. The threshold counts retain them.

| Isolated case | GHz · az / el / pol | Original dBsm | Compiled dBsm | Δ dB | Depth dB |
|---|---|---:|---:|---:|---:|
| Tapered, magnetic | 3.938776 · 0° / 20° VH | −375.956 | −380.822 | −4.866 | 323.795 |
| Tapered, dielectric | 8.714286 · 0° / 30° VH | −383.164 | −380.711 | +2.453 | 323.641 |
| Tapered, dielectric | 6.326531 · 138° / 30° VV | −86.5315500784313 | −86.5315500784295 | +1.75 × 10⁻¹² | 59.065 |
| Rectangular, dielectric | 8.714286 · 79° / 30° HH | −86.8433654128910 | −86.8433654128905 | +4.97 × 10⁻¹³ | 65.273 |

The one miss was 351.514 dB below the stronger co-polar peak at that frequency and elevation, with a complex difference of 1.93 × 10⁻²⁰ m. It was the sole miss among 51 samples in the 320–330 dB depth band. Every other 10 dB band had zero misses. The whole-vehicle subset had zero changes above 0.000001 dB in any of its 4,320 complex samples. The largest dB change was −1.03 × 10⁻¹¹ dB on the magnetic forward-tip vehicle, 10 GHz, 7°/0° VH, both levels −106.873719 dBsm at six decimal places, 46.729 dB down.

The signed difference is compiled minus original. Depth is below the largest original level over azimuth at that shape, coating, frequency, elevation and polarization. No depth is excluded. Both methods use 10 log₁₀(4π |F|²) for a complex amplitude F in meters. For counts and tables, a floor of 10⁻¹⁰⁰ square meters assigns −1,000 dBsm to an exact zero. Exact zero counts are given separately. In a level plot, downward triangles mark these zeros just below the lowest finite point. The extra co_depth_dB column uses the stronger of the two original co-polar peaks at the same elevation and frequency to contextualize cross-polar nulls. Plots select the largest absolute change separately for each case and polarization, then display **every azimuth** on that cut. For cuts with a difference above 10⁻⁷ dB, the largest absolute shift is marked on the difference plot.

| Shape | Magnetic | Dielectric |
|---|---|---|
| Isolated rectangular | [VV, HH, VH](fins_rectangular_magnetic.png) | [VV, HH, VH](fins_rectangular_dielectric.png) |
| Isolated tapered | [VV, HH, VH](fins_tapered_magnetic.png) | [VV, HH, VH](fins_tapered_dielectric.png) |
| Isolated swept | [VV, HH, VH](fins_swept_magnetic.png) | [VV, HH, VH](fins_swept_dielectric.png) |
| Rocket, forward tips | [VV, HH, VH](vehicles_forward_magnetic.png) | [VV, HH, VH](vehicles_forward_dielectric.png) |
| Rocket, standard tips | [VV, HH, VH](vehicles_standard_magnetic.png) | [VV, HH, VH](vehicles_standard_dielectric.png) |
| Rocket, aft tips | [VV, HH, VH](vehicles_aft_magnetic.png) | [VV, HH, VH](vehicles_aft_dielectric.png) |

## Reproduction

Run `bash PO_REVIEW_6/R10/run.sh` from the review root on Linux x86-64 with Git, the project's Python environment, NumPy, pandas and Matplotlib 3.7 or newer. The driver obtains missing Git objects by hash and extracts sources in temporary storage. Run `python -B PO_REVIEW_6/R10/check.py` to verify the archived results offline.

The stored [fin fields](fins_original.npz) and [vehicle fields](vehicles_original.npz) pair with their respective [fin bit differences](fins_xor.npz) and [vehicle bit differences](vehicles_xor.npz). [The reader](fields.py) recovers both complex128 arrays by applying bitwise XOR and tests the reconstruction against the actual compiled output during packaging. Array axes are azimuth, elevation, frequency and polarization (VV, HH, VH). The first three coordinates are included. Run `python -B PO_REVIEW_6/R10/score.py` to regenerate all tables and selected plots. To inspect another cut use `python -B PO_REVIEW_6/R10/score.py fins swept_magnetic 2 15 cut.png`. The arguments give workload, shape and coating key, zero-based elevation index, zero-based frequency index and destination.

I cross-compiled 596312f7 phase.c for Windows x86-64 with Zig 0.14.1 on Linux. Both the shipped DLL and the scratch build were PE x86-64 files exporting ghost_phase_sums, as shown in the [build check](windows.txt). I did not run the DLL on Windows or claim a byte-for-byte match to the Zig 0.13.0 release build. To repeat that supplementary check with the Python ziglang package and GNU objdump, run `bash PO_REVIEW_6/R10/windows.sh`.
