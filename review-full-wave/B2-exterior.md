# B2 follow-up on the sharp disk and the outgoing sphere resonance

**Both benchmarks passed at the specified loss on a CPU. The disk needs accurate rim fields and angular harmonics. The sphere needs the correct geometry and the correct location of a narrow physical pole.** Neither benchmark was fixed by adding interior points to the coarse RWG system.

From the root of `codex/full-wave-review`, run `sh review-full-wave/run.sh B2exterior`. See the [environment](README.md) and [input data and output tables](data/exterior). The command compiles the kernels, recomputes the new experiments, regenerates the charts and checks the results. It uses cached GHOST cuts and the [previous interior-point controls](data/deep/probe_cuts.csv). Set `FRESH_GHOST=1` on the command to recompute the GHOST references as well. Use GHOST at ababc8cf5, as on this branch.

## Scope and references

I wrote the RWG experiment, outgoing-source solvers, Mie series, adapters and tests as Codex review code outside GRIM. GHOST is the existing body-of-revolution engine **in GRIM**. I ran it separately with its opposite time convention, conjugated impedance and meridional VV mapped to global HH. No product code changed. These are solutions of the local impedance model. They do not measure the error of representing a real layer by an impedance.

* Both objects are closed and fully coated. The impedance is **0.01 + 188.365156834i Ω** at every frequency in the exp(−iωt) convention. The physical dimensions stay fixed. The sphere radius is 87.939121 mm. The sharp cylinder has a 115.919750 mm radius and a 35.975095 mm thickness. The disk axis is +x. Its corners are square.
* One cut has 362 co-polar looks, azimuth 0° to 180° from +x toward +y, elevation 0°, HH and VV. A miss is an absolute error strictly over 3 dB. Weak means more than 20 dB below the reference peak across both polarizations in that cut. Every look counts. The signed difference is test minus reference.
* [Cuts](data/exterior/cuts.csv) give both levels in dBsm, signed differences, depth, change on refining the reference and the miss flag. [Summary](data/exterior/summary.csv) includes each worst look. Numerical reference changes are sensitivities, not rigorous error bounds. Agreement with another calculation at the same dimensions does not cover uncertainty in those dimensions.

![Monostatic level and signed difference versus azimuth](data/exterior/cuts.png)

## What failed on the sphere

At **1,438.669571566 MHz** the full Mie series gives −3.387302 dBsm. Omitting only the transverse-electric term of degree 6 (TE6) gives −16.069104 dBsm. For size parameter x = ka, let d = j′ + j/x and p = h′ + h/x for the regular spherical Bessel function and outgoing spherical Hankel function, respectively. With z = Zs/η, this TE coefficient is (j − i z d)/(h − i z p). The test frequency comes from the lossless reactance condition. With the actual loss the isolated coefficient reaches maximum squared magnitude at 1,438.669757 MHz. Its half-power points are 1,438.291642 and 1,439.050275 MHz. The **0.758633 MHz** width is for this term. Interference makes the full RCS asymmetric.

On a sphere the 13 orders of TE6 share one pole. At fixed frequency, the analytic impedance pole −iηh/p is −0.054112 + 188.365148i Ω. Holding the resistance at 0.01 Ω puts the line of varying reactance 0.064112 Ω from the pole in the complex impedance plane. This sets the natural reactance half-width for the pole factor. All physical cuts keep the material fixed. The pole calculation is a matrix diagnostic.

The flat 720-triangle RWG operator splits the 13 orders into groups of 4, 5, 3 and 1 at reactances **188.153151, 188.885872, 189.475525 and 189.484208 Ω**. Even the closest is 3.31 analytic half-widths away. A representative of each group puts at least 99.98% of the sampled radial E and ηH harmonic power in radial ηH of degree 6 at 1.3 radii, using degrees 1 through 13. This identifies the radiating mode. Each retained eigenpair has a relative pencil residual below 10⁻⁸. [Pole data](data/exterior/poles.csv) show the displacement on 1,280 and 2,000 triangles too. Splitting shrinks overall, but the closest pole can move farther away.

At 0° VV the original system gave −22.053 dBsm, or −18.665 dB relative to Mie. All 362 looks failed with or without the earlier interior points. The response belongs in the exterior field. Suppressing a spurious interior TE5 mode was useful in the [previous case](B2-followup.md). It cannot restore a displaced TE6 peak.

**Geometry matters in its own right.** At fixed frequency the exact sphere with a 20 μm smaller radius is down 4.242 dB. A 20 μm larger radius changes it by −0.882 dB. See [radius.csv](data/exterior/radius.csv). The coarse mesh changes both the boundary and the approximation space. These tests do not allocate separate percentages to each cause.

![TE6 line shape and mesh splitting with disk harmonics](data/exterior/mechanism.png)

## What failed on the disk

The original 442 triangles have a maximum edge of 0.1651λ. At 1.500 GHz, using the finer 10× GHOST reference, the original mesh misses 206/362, including 71/71 weak looks. The previous 3× comparison gave 207 misses. The change is in the reference. Increasing near and far integration accuracy leaves 208 misses. Adding interior points leaves 220. The 958- and 1,460-triangle runs miss 160 and 140. One extra band at the rim gives 227 misses on the coarsest family and 104 on the finest. A single band is unreliable.

I fixed incidence at 90° and rotated reception around +x. A Fourier transform of the complex co-polar field gives the paired ±m contributions at exact backscatter. Their sum reproduces the directly computed RCS. The following substitutions isolate an error by replacing one complex pair in the 442-triangle solution. They require the independent answer and are diagnostic only.

|90° look|RWG dBsm|GHOST dBsm|Difference dB|Depth dB|Pair replaced|After substitution dBsm|Full ring solve dBsm|
|---|---:|---:|---:|---:|---:|---:|---:|
|VV|−22.684|−9.550|−13.134|8.575|±1|−9.589|−9.551|
|HH|−10.608|−22.883|+12.275|21.908|±4|−20.998|−22.892|

At VV the ±1 field changes from −0.1356 + 0.3099i to −0.1116 + 0.6998i in wavelength units. The outgoing solve shows a resonant excursion that the coarse RWG sweep misses. Over ±10 MHz the complex amplitude fits a linear background plus a simple pole at approximately **1,500.918 − 5.541i MHz**. Holding out both ±5 MHz samples gives a maximum complex prediction error of 0.000027λ at those samples. This local fit describes the calculated harmonic. It is not an independent measurement of an eigenfrequency. GHOST checks total RCS at three frequencies. The HH error instead involves the phase of ±4 in a cancellation. See [sweep](data/exterior/disk_scan.csv), [fit checks](data/exterior/fit.csv), [RWG](data/exterior/rwg_modes.csv), [rings](data/exterior/ring_modes.csv) and [substitutions](data/exterior/substitution.csv).

The rim is a separate resolution test. With the geometry, test points, weighting and bulk sources held fixed, extending pairs of source lines toward each corner through 0, 2, 4, 5 and 6 decades gives **153, 83, 0, 0 and 0 misses**. At five decades, using ordinary area weighting instead gives 178 misses. Dropping the axial source family gives 63. These changes establish sensitivity to the edge representation and fit. They do not establish a universal RWG edge size or prove the rim explains every RWG error.

## What worked

The independent solve uses outgoing electric and magnetic point dipoles placed **inside** the object. Their fields obey the exterior Maxwell equations and radiation condition. Only the exterior impedance residual Eₜ − z n×(ηH) is fitted on the actual surface. No Mie or GHOST values enter the linear system. There are no interior field constraints. For the primary ring solve, singular values below 10⁻¹¹ of the largest value of the column-scaled matrix are discarded. That is numerical regularization. No impedance is adjusted.

* [Ring kernel](rings.cpp) and [driver](outgoing.py) separate the azimuthal Fourier orders 0 through 11. Opposite orders contribute equally in the co-polar cut. The sphere uses 48 source rings at 0.55 radius, with 96 meridian test points on the true sphere. The disk uses both azimuthal dipoles and axial dipoles in its interior. Near each rim the two source lines have inward offset pairs (b, 0.83b) and (0.83b, b) in wavelengths, with six intervals per decade from b = 0.055 to 0.00000055. They let the two faces vary separately. In the squared residual the area weight is multiplied by min(1, distance to rim / 0.06λ). This reduces the influence of the most singular region on a finite fit. Neither geometry nor physical loss changes.
* [Three-dimensional control](point_sources.py) uses 360 radial source locations, electric and magnetic dipoles, 720 independent test locations and rank-revealing QR. It uses the spherical boundary directly without rotational symmetry reduction. Its largest difference from Mie at the test frequency is 0.000000182 dB. It was tested only on the sphere.
* [Refinement](data/exterior/refinement.csv) increases the disk fit from 1,056 × 448 to 1,400 × 576 per order, extends through order 14, increases quadrature, changes offsets and uses a 10⁻¹² cutoff. Maximum changes are 0.431, 0.012 and 0.147 dB at 1.495, 1.500 and 1.505 GHz. This controls several numerical choices together. The reported primary run uses the same settings at all three frequencies.

## Results and reference sensitivity

|Body and reference|GHz|Misses|Weak misses|Largest absolute difference, dB|Largest reference change, dB|
|---|---:|---:|---:|---:|---:|
|Disk, GHOST 4× to 6×|1.495|0/362|0/161|0.356|0.286|
|Disk, GHOST 6× to 10×|1.500|0/362|0/71|0.098|0.092|
|Disk, GHOST 16× to 24×|1.505|0/362|0/14|0.709|0.433|
|Sphere, Mie 36 to 52|1.438669572|0/362|0/0|<0.000001|<0.000001|
|Sphere, GHOST 192 to 384|1.438669572|0/362|0/0|0.057|0.219|

The sphere [band test](data/exterior/band.csv) includes the center. All 6,878 looks at 19 frequencies within ±3 MHz agree with Mie to under 0.000001 dB. The exact sphere is isotropic, so these angles test consistency. They are not 362 independent shapes. On the center cut the worst GHOST discrepancy from Mie dropped through 16.744, 1.771, 0.276 and 0.057 dB with 48, 96, 192 and 384 straight segments along the meridian.

For the disk the multipliers scale only GHOST's mesh reference frequency. At 1.505 GHz and 24° HH the reference moved 5.500 dB from 4× to 6×. At 16× to 24× the change shrank to 0.433 dB. The ring result and finest GHOST cut differ by 0.709 dB at this null and its mirror. The solver tests cover three disk frequencies, not the entire band. The blue band in the difference plots marks ±3 dB. Gray shows the change on refining the reference.

![Cuts on either side of 1.500 GHz](data/exterior/flanks.png)

## Desktop cost and build decision

The [timings](data/exterior/timing.csv) cover assembly, solution and all 362 looks for one frequency per fresh process, excluding Python startup, compilation, I/O, plots and separate reference solves. Peak resident memory includes the interpreter. This was a four-CPU Linux allocation with 16 GiB on an AMD EPYC 9V74 host, four OpenMP threads, one BLAS thread and complex double precision. Treat the times as measured examples on shared hardware. They do not predict a specific Windows processor.

|Case|Seconds|Peak MiB|
|---|---:|---:|
|Sharp disk, 1.500 GHz|6.61|670|
|Denser disk, 1.500 GHz|16.53|985|
|Sphere, rings|0.61|169|
|Sphere, 3D points|1.18|136|

**Build decision.** Both test cases fit comfortably in 32 or 64 GB. The disk timing depends on rotational symmetry. Even storing one dense complex-double square matrix with 448 coefficients per order and 23 signed orders would take about 1.58 GiB, before oversampling, factorization and workspace. A general CAD body may need many more coefficients. The 3D sphere control shows only that the narrow peak can be recovered without reducing by symmetry.

**Code finding.** I found no specific implementation defect responsible for these two misses. This review tests standalone kernels.

**Method limit.** Coarse flat RWGs can shift real resonances. The interior-field correction still has a role for interior contamination. Neither a residual alone nor a fixed edge fraction certifies the pole location.

**Improvement to test in the general solver.** Retain the true curved boundary where available and enrich the approximation locally on both faces meeting a sharp rim. Require the complex response through a nearby resonance and the weak nulls to converge against these cuts before treating that approach as validated for arbitrary coated CAD. These two passing examples do not establish that the proposed single-precision solver has passed.
