# B2 with all 3D unknowns coupled

**The sharp disk is tractable in 3D. The four-fin rocket fits in memory, but the evidence rules out accepting its numbers.** The rocket already loses accuracy at weak looks with the fins removed. Adding fins introduces a much larger boundary error.

Run `sh review-full-wave/run.sh B2coupled` from the root of `codex/full-wave-review`. Use the [review environment](README.md) with Triangle installed. The command builds the kernels, repeats the 3D experiments, reads the GHOST references, computes the direct surface checks and redraws the figures. Set `FRESH_GHOST=1` on that command to regenerate the GHOST cuts too. The replay writes large temporary coefficient files locally in data/coupled. Every reported level and signed difference is in [ghost_cuts.csv](data/coupled/ghost_cuts.csv) or [fin_pairs.csv](data/coupled/fin_pairs.csv). The [summary](data/coupled/summary.csv) gives the counts and worst looks.

## Scope of the comparison

I built these solvers and test surfaces for the Codex review, outside GRIM. The independent reference for the two round objects is GHOST in GRIM at ababc8cf5. I reused the [previous sharp disk references](B2-exterior.md) and ran GHOST on the 96-inch ogive body with its fins removed. Its body-of-revolution solver cannot represent four separate fins. The finned comparisons are tests of numerical consistency. No GHOST result for an unfinned rocket is scored as truth for a finned rocket.

The test is the local surface-impedance problem in complex double precision. Every external face, including the thin fin walls, has **0.01 + 188.365156834i Ω**, exp(−iωt). The GHOST input uses the conjugate for its opposite convention. The same impedance applies at all three frequencies. The monostatic plane wave cut runs 0° to 180° from +x toward +y at elevation 0°. HH and VV give 362 looks. GHOST meridional VV maps to global HH. Levels are dBsm. All differences are signed, first column minus second. Counts use strictly over 3 dB in absolute value. Weak means more than 20 dB below the peak across both polarizations in the comparator cut. No looks are excluded.

## What changed from the ring experiment

The [new assembly](tracks.cpp) evaluates fields at arbitrary 3D coordinates. The variables are strengths of electric and magnetic dipoles distributed along internal curves. A closed source curve has its own center, frame, radius and independently fitted constant, sine and cosine coefficients. A straight source has an independent Legendre expansion. Both electric and magnetic dipoles exist on each curve. All coefficients interact with every test point. The [solve](coupled.py) uses one rectangular matrix per frequency and solves for all directions together. There is no requirement for any axis, orbit, reflection or equal sectors in this matrix. No angular block diagonalization, mirrored currents, mode doubling or averaging of opposite looks is used in the candidate.

For each test point take orthonormal tangents t and b with t×b = n, write h = ηH and z = Zs/η. The two residuals on the **total** field are E·t + z h·b and E·b − z h·t. Source fields radiate outward. The right side cancels the incident residual. The monostatic far field comes from direct integration of the sources in the requested direction. No GHOST values enter the fit.

The circular source paths follow the rounded skin approximately. I independently tilted and displaced the source curves, staggered the sampling rows and perturbed the spacing within each row. The finite fins use straight paths. The [disk layout](solid_disk.py) borrows meridian point locations from the earlier study. I also used the old round-body calculation for preliminary spacing trials on the round controls. Every scored candidate, including both unfinned hull cuts, uses the fully coupled 3D matrix. These hand-built paths still require shape knowledge. The general field kernel uses custom source placement. The study leaves automatic CAD placement and the existing RWG kernel unchanged.

The first disk solve uses column scaling and rank-revealing QR. The faster trials use Hermitian normal equations with a squared penalty of 10⁻¹⁴ on the scaled coefficients, except for 4 × 10⁻¹⁴ on the first coarse hull. This is numerical regularization only. Normal equations square the condition number. The QR disk control and field checks matter for this reason. The rocket has no high-precision QR confirmation.

## Disk and unfinned rocket

The sharp disk, axis +x, has radius 115.919750 mm and thickness 35.975095 mm. The two rims remain square. The [body](fuselage.py) has a 4-inch barrel radius, 10-inch tapered tail, 24-inch tangent ogive and overall length 96 inches. The nose points along +x. Rounding the body into a faceted STL would change this experiment.

At 1.500 GHz, the order-5 disk QR solve uses 8,064 rows and 3,300 complex unknowns. It has full numerical column rank. The fast order-5 check changes the random sampling seed too. The order-7 run uses 10,080 rows and 4,500 unknowns, stronger offsets and a denser angular sample. All three have zero misses, including the 71 weak looks. The QR run's worst look is 32° HH, −21.450 versus −21.096 dBsm, −0.354 dB at 20.122 dB down. The GHOST change there is 0.049 dB.

For the unfinned body the [GHOST sweeps](hull_ref.py) use settings of 14, 24 and 36 elements per wavelength, with the ogive polyline also refined. The first two differ by more than 3 dB at 27 looks. The last two have no such disagreements and a maximum change of 1.365 dB. The 3D trial with 3,714 unknowns misses 140 looks against the finest GHOST sweep. Increasing to 6,402, with closer spacing and more tests toward the pointed nose, leaves 26/362 misses. All 26 are among the 306 weak looks. At 65° HH the result is −28.375 versus −43.426 dBsm, +15.051 dB at 54.573 dB below peak. GHOST moved 0.797 dB there. Reference changes throughout are numerical sensitivities, not guaranteed error bounds.

![Levels and signed differences against GHOST](data/coupled/reference.png)

At 1.505 GHz the first order-7 design misses two looks. The test at 156° HH is −46.518 dBsm against −43.258, or −3.260 dB at 36.939 dB down. I added a fifth decade of rim sources, increased the source density from five to six intervals per decade and the meridian test rule from seven to nine points per panel. I used 18 staggered azimuths per row on the new grid and 20 on the previous one. At that same look the new result is −42.546, or +0.712 dB. GHOST changed 0.433 dB from 16× to 24×. This is an observed refinement after a failure. The saved tables include the failed trial as well.

I reran all three frequencies with that same finer setup, using 12,960 rows and 5,700 unknowns. **Zero of 1,086 looks missed, including zero of 246 weak looks.** Disk multipliers below refer only to GHOST's mesh reference frequency. The final 1.500 GHz solve took 47.8 seconds and 2.23 GiB peak RSS.

|GHz|Worst look|Test dBsm|GHOST dBsm|Difference dB|Depth dB|Weak looks|GHOST refinement|Maximum change dB|
|---|---|---:|---:|---:|---:|---:|---|---:|
|1.495|90° VV|−11.097|−10.517|−0.581|11.415|161|4× to 6×|0.286|
|1.500|148° VV|−20.175|−20.071|−0.104|19.096|71|6× to 10×|0.092|
|1.505|156° HH|−42.546|−43.258|+0.712|36.939|14|16× to 24×|0.433|

![Both sides of the disk resonance](data/coupled/flanks.png)

## Four finite tail fins

I used the nominal small-tail-fin geometry from issue 81, rotated 12° about +x. In inches the fin starts at axial positions 2 and 8 at radial station 3.4 and ends at 0.667 and 3.667 at station 6.4. Its thickness is 0.197 inch, or 0.0250 wavelength at 1.500 GHz. Each slab extends into the body. I tested only the exterior boundary. The [finned generator](tail_trial.py) clips the body under the fins and computes the intersection of both broad faces and the two sloping walls with the tapered body. All four fins include the tip wall. The same matrix couples all these surfaces to the full body.

|3D run|Matrix rows × columns|Seconds|Peak process MiB|Held-out fin faces|Held-out fin walls|Reciprocity defect|
|---|---:|---:|---:|---:|---:|---:|
|Coarse|14,520 × 4,582|52.8|1,824|28.3%|126.0%|10.6%|
|Middle|19,422 × 6,562|165.5|3,500|25.2%|87.1%|15.2%|
|Fine|25,960 × 8,578|330.3|5,905|24.9%|85.0%|21.2%|

These refinements increase the number of chordwise source lines per fin from 16 to 23 to 30, their polynomial degree from 5 to 6 to 7, and the body and fin test counts. Four additional source lines follow the sloping edges of each fin. The fine trial uses the same body layout as the refined unfinned control, with covered tests removed. Test weighting drops near the rim and fin junction. I did not force the same solution on copies of a fin.

**Independent equation checks.** The [held-out tests](boundary3d.py) sample 160 new points per fin region away from the very corners and up to 160 on the hull. The [residuals](data/coupled/boundary.csv) are the Frobenius norm of the two total impedance residuals across samples and all looks, divided by the corresponding incident norm. The test uses different quadrature for evaluating the fields and no fit weights. These percentages are field residuals, not RCS percentages. The refined unfinned body gives 0.243% on the sampled curved skin. With fins the fine run gives 33.1% there. On the narrow edge walls the residual barely improves between the last two runs. The high residual on the walls is direct evidence that the fitted currents do not adequately enforce the specified coating boundary condition.

Reciprocity supplies a second check independent of GHOST. With the full complex transmit and receive response S across the 362 channels, I measured ‖S − Sᵀ‖F / ‖S‖F. For the 4,500-column disk this is 0.076%, and for the refined unfinned hull it is 0.643%. With the fins it grows to 21.2%. The weighted fit residual alone conceals this problem. More source lines in this family do not establish convergence. The experiment does not separate the contributions of finite basis error, conditioning and sampling to the remaining failure.

**Numerical comparisons.** The last two coupled trials differ by more than 3 dB at 98 of 362 looks, all among the 297 weak looks of the fine trial. In 26 cases the gap exceeds 6 dB, so at least one trial must miss the same truth by over 3 dB. At 17° VV, the middle and fine results are −48.668 and −32.968 dBsm. Their signed difference is −15.700 dB, with the fine result 42.849 dB below its peak. At least one of these two values is off by at least half the gap, about 7.85 dB. This argument cannot identify which one.

I also ran the earlier [two-current triangle solver](comparison3d.py) on three meshes as a separate comparison. Only this comparator uses two reflection planes for cost. J transforms as a polar vector and M as an axial vector, with opposite parities. The [full unreduced check](data/coupled/rwg_check.txt) at six azimuths and both polarizations on 568 triangles agrees to 2.2 × 10⁻¹⁴ in complex amplitude with the same quadrature. The two finer comparison meshes, 4,096 and 5,192 triangles, differ by over 3 dB in 206 of 362 looks. Comparing the fine outgoing solution with the finest RWG result gives 257 disagreements over 3 dB. The methods approximate the geometry differently. Neither comparison supplies a defensible error bound for the finned rocket.

![Finned rocket convergence by azimuth](data/coupled/four_fins.png)

![Finned cross-method and coarse-to-fine differences](data/coupled/cross.png)

## Desktop and decision

[Timings](data/coupled/timing.csv) are wall times for matrix and illumination assembly, solution and far fields of all 362 looks on one frequency, including residual evaluation. They exclude reference generation, generating the sites, compilation, plotting and the additional held-out checks. Peak RSS is per process on a shared Linux allocation with four CPUs and 16 GiB, with up to four threads per run. Some trials overlapped. The times are examples, not an isolated processor benchmark. The largest measured trial took 5.51 minutes and peaked at 5.77 GiB. These cases fit either 32 or 64 GB. No time or accuracy claim is made here for the larger 3 GHz vehicle case or the proposed single-precision Windows build.

* **Code finding.** I did not identify a GRIM code defect. I changed only standalone review files.
* **Method limit.** This fully coupled experiment can resolve the disk. It fails the accuracy test on the round hull and the consistency and boundary tests on the finned body.
* **Next solver test.** Keep the physical impedance. Test a different local approximation over both broad faces, the finite walls and the root together. Require held-out field and reciprocity improvement as well as convergence of individual looks. Agreement with the unfinned GHOST cut cannot qualify the four-fin calculation.
