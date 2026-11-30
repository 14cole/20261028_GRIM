# Cylindrical modes and independent component scattering matrices

The two prototypes answer different questions. Cylindrical transmission and PEC formulas make a strong independent reference when a body is truly circular. Numerical transition matrices can also preserve literal polygon boundaries and reduce the coupled problem for repeated, separated components. The latter is the more relevant follow-up for general input. The root airfoil has one connected component and provides no opportunity for this particular decomposition.

All numerical jobs use main `394f7826bd80e69c71cd0d749424bcf45331c0be`, the pinned Linux release environment, one assembly/BLAS thread and 180 monostatic angles from 0° to 358° at 2° intervals, with complex TE/VV and TM/HH outputs. The fresh-process wall time includes interpreter startup, geometry read, independent local construction and export. The inner timer starts immediately before reading the .geo. Parent `.host.json` files and worker JSON records distinguish the two clocks. The single frequencies and synthetic inputs are intentional workload limits. Both prototypes run from Python with SciPy LAPACK. Production also uses its packaged native libraries. The measurements are CPU tests on Linux; Windows, physical 32 GB desktops and physical ground truth on these polygons remain open.

## Literal polygon component maps

Each local problem uses the release's bistatic P1 Galerkin solver to sample a complete 40×40 incoming/outgoing response at a single frequency. Fourier projection creates a dense non-diagonal map from regular cylindrical waves to outgoing cylindrical waves around that one **literal polygon**. Graf translation between disjoint circumscribing disks couples the bodies. A single multi-right-hand-side dense solve per polarization produces all 180 monostatic fields. The angular unknown count is the number of bodies times `2L+1` per polarization at order L. The local solver still uses Galerkin. Only the global interaction representation changes. Exact translations of identical segments and material data share a map during that run. No results or matrices survive between user jobs. The experiment reuses neither rotations nor nearly matching shapes. This approach has precedent for particle scattering. [Lai, Kobayashi and Greengard, 2014](https://pubmed.ncbi.nlm.nih.gov/25321255/) · [Martin, 2D addition theorems](https://www.cambridge.org/core/books/abs/multiple-scattering/addition-theorems-in-two-dimensions/E6777A43E6524FA3234F38C790ED3F83)

The research acceptance check assembles the shapes independently at two local densities. For each density it compares two angular cutoffs, then compares the results across local densities. A job passes if all maximum differences are within 0.001 of the relevant channel peak and the final scaled matrix condition estimate is below one million. These are experimental change and algebraic checks. No study-wide error bound follows. The shipping comparison uses Standard Automatic and its native gates. Both routes write the same numerical NPZ with all 360 complex samples. The polygon benchmark excludes GRIM GUI setup, recovery and GRIM metadata export on both sides.

| Literal fixture | Frequency (GHz) | Fresh wall, shipping → checked maps | Peak process RSS, MiB | File read through numerical export, seconds |
|---|---:|---:|---:|---:|
| Two different shapes | 5 | 1.438 → 1.835 s | 113.6 → 112.8 | 0.994 → 1.166 |
| Six bodies, two shapes | 15 | 3.633 → 1.616 s | 141.8 → 113.4 | 3.094 → 1.067 |
| Six bodies, six shapes | 15 | 2.803 → 2.478 s | 141.2 → 113.9 | 2.320 → 2.054 |
| Twenty bodies, two shapes | 15 | 14.910 → 4.844 s | 414.5 → 116.5 | Full-process total includes refusal and retry |

The first three rows are medians of three interleaved fresh processes per method. The two-body and six-unique ranges overlap. The six bodies built from two repeated shapes had disjoint wall ranges. Rerun variation is recorded in `summary.json`. The last row is a single shipping job against a replay of the complete two-attempt research sequence. An 8→16 panels-per-edge attempt refused when TE changed by 0.114%. A fresh 16→32 retry passed with TE change 0.0401%. The 4.844 s counts the refused process (1.883 s) and retry (2.961 s) in full. Kernel high-water RSS was obtained on both runs, including the refusal. The 20-body array spans 0.166 by 0.126 m, approximately 8.32 by 6.29 free-space wavelengths at 15 GHz. The largest shipping system was 2,450 unknowns. The final reduced system was 380 at L=9, plus two small local-boundary problems at each local density. Gains are specific to this repeated array.

| Job | Checked map discrepancy TE / TM | Standard discrepancy TE / TM | Fine reference's own preceding refinement, TE / TM |
|---|---:|---:|---:|
| Six, two shapes, 15 GHz | 0.0263% / 0.00959% | 0.0642% / 0.0847% | 0.0115% / 0.00947% |
| Twenty, two shapes, 15 GHz | 0.0571% / 0.0302% | 0.1101% / 0.0679% | 0.0610% / 0.0292% |

References are independent *monolithic assemblies* on the same literal geometry with P3 refined to 24 panels per original edge for six bodies and 12 for twenty. The preceding refinements used 16 and 8 panels/edge. Shared library code prevents interpreting these as independent physics codes. The last-row reference uncertainty is particularly material. Width alone would miss complex phase errors; every discrepancy here uses the maximum complex difference divided by the reference channel's peak.

**Failure cases.** The tighter polygon pair still has disjoint circumscribing disks. For 5 GHz P1 local maps at six panels per edge, L=7 gave TE/TM discrepancies of 0.050% / 0.012% against the P3 reference. Increasing far-field-recovered modes to L=19 drove these to 24.4 and 21.4 *times* the reference peak. The scaled global matrix condition was about 1e31. Doubling angular samples from 40 to 80 still produced 15.6 and 5.27 times peak. The isolated far samples have finite precision. Weak high harmonics can be amplified by translating outgoing Hankel functions into a neighboring disk. The evidence establishes instability of this particular far-field recovery. Its attribution to high-mode roundoff is consistent with the condition and cutoff sweep. It does not establish failure of directly computed near-field scattering matrices. A separate fixture has geometrically disjoint slender polygons and intersecting enclosing disks. Its decomposition rejects before solving. A group strategy or another representation is required there.

**Decision.** With frequent separated components, investigate constructing scaled local maps directly from boundary densities or near-field proxy sources. Compare complete **checked** jobs on actual user fixtures with all setup and refusals charged. Include high-frequency bodies, heterogeneous coatings, rotations, unique shapes, small separations, and nested or intersecting enclosing disks. Keep the existing global solver for each connected cluster and verify the global field against a separate discretization. There is no evidence for general replacement of Dense or Compressed. No production files changed.

## Exact circular cylinders

The modal solver fits circles to the polygon vertices, forms diagonal single-body scattering coefficients from Bessel/Hankel functions and transmission conditions, and couples bodies using Graf's addition theorem. It supports several disjoint PEC or homogeneous dielectric disks and concentric dielectric coatings on PEC. The largest grid used 16 disks. The scaled system uses `abs(H_n(k a))` on the outgoing coefficients, a dense direct solve and a condition calculation. The expansion uses e^(+iωt), outgoing Hankel functions of the second kind and the solver's bare amplitude `B = −4i f`. `modes.py` explicitly uses the GHOST phase convention and center translations. [DLMF, Graf's addition theorem](https://dlmf.nist.gov/10.23#iii) · [Martin, multiple scattering](https://assets.cambridge.org/97805218/65548/excerpt/9780521865548_excerpt.pdf)

- For isolated PEC, homogeneous magnetic dielectric and coated PEC circles, the PEC complex amplitude and the two transmission widths matched the repository's separately coded single-cylinder series within 2.9e−15 relative.
- Independent MFS code on the same asymmetric PEC/magnetic dielectric pair agreed to 6.12e−15 TE and 2.69e−15 TM at 10 mm clearance. At 0.25 mm clearance it agreed within 2.63e−9 TE and 4.09e−14 TM. Scatterer data, translations, material loss, the angle arrays, and both polarizations were matched explicitly. Separate implementations use equivalent sources versus translated harmonics.
- At 5 GHz, two successive angular enrichments below 1e−6 stopped at L=18 for 10 mm separation, L=54 for 0.25 mm, and L=72 for 0.02 mm. At the smallest gap the external comparison is a higher-mode reference from the same code. L=12 understates the converged TE field by a peak-normalized difference of 4.2e−4 at that gap. Native GHOST agrees to within 0.014% for both channels when the normal pair is drawn with 256 chords per disk.
- For nine ideal circular PEC/dielectric cylinders at 15 GHz, all mode enrichments included, file-to-field cost was 0.231 s, fresh wall 0.766 s, peak RSS 70.9 MiB. Standard on the 64-chord inputs took 5.209 s, fresh wall 5.754 s, peak 215.5 MiB. These represent *different boundaries*. TE differs by 0.654% and TM by 1.173%. The circle route writes the raw NPZ; the shipping circle comparison also performs GRIM export, reads it back and writes the NPZ. The separate polygon experiment uses identical numerical export for both routes.

**Geometry controls.** Every vertex of a regular octagon fits a perfect circle. For an asymmetric pair of actual octagons, refined P3 monolithic fields differ from the fitted-circle fields by 12.65% TE and 12.68% TM. The last same-octagon P3 refinement changes only 0.00166% and 0.00158% respectively. On the 128-chord case the difference shrinks to 0.0520% / 0.0557%. High index amplifies the issue. A 128-sided lossy dielectric with relative permittivity 25−0.05i and relative permeability 1, coupled to PEC at 15 GHz differs from the corresponding perfect circles by 2.42% TE, 0.138% TM. The two P3 refinements on that same 128-sided input agree within 0.00011% TE and 0.000027% TM. Increasing to 256 actual sides reduces circle/polygon discrepancy to 0.604% TE, 0.0347% TM. The single deliberate dent was detected. Fitted radius residuals and low algebraic residuals cannot detect the physical error of replacing a coarse regular polygon by a circle.

**Decision.** Keep the analytic method as an independent benchmark and a potential backend only with true circular primitive semantics. The distributed sample `airfoil.geo` is one exact-endpoint-connected graph containing all 350 line primitives. Tolerances up to 1e−6 of bounding span yielded the same count. Across the root airfoil and `tools/GHOST` sample catalog, 21 .geo files represented 20 distinct SHA-256 contents. The prototype's one-closed-polygon-per-segment reader admitted zero analytic-circle or multi-polygon cases directly. The catalog includes BoR geometries, sheets, open segments and other formats. This measures immediate compatibility with this narrow implementation; it gives no estimate of the distribution of user workloads.

## Reproduction

Use the root release requirements on Linux and the specified main commit. Save the directory path in `GRIM_REPO`. Run from this report directory. Running all scripts regenerates the local geometry files, raw arrays and timing records; use a clean copy. The mode order is L, covering integer harmonics from −L through L. Literal P3 controls reuse the same straight edges; the N setting multiplies subdivisions along each existing edge.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python reproduce.py "$GRIM_REPO"
python probe.py "$GRIM_REPO" --jobs
python controls.py "$GRIM_REPO"
python local/sweep.py "$GRIM_REPO"
python local/extra.py "$GRIM_REPO"
python local/stability.py "$GRIM_REPO"
python local/repeat_checked.py "$GRIM_REPO"
python local/larger.py "$GRIM_REPO"
python local/larger.py "$GRIM_REPO" --follow
python local/twenty_retry.py "$GRIM_REPO"
python inventory.py "$GRIM_REPO" > inventory.json
python verify.py --mfs ../mfs/results > summary.json
```

The circle jobs' .geo fixtures, raw TE/TM, richer production .grim exports and fresh-process records are in `fixtures/` and `results/`. Exact noncircular geometries, measured local and monolithic jobs and refused jobs' reasons are in `local/`. Each .npz stores 180 angles and both complex fields. The independent MFS arrays are covered by the neighboring investigation. Omitting `--mfs` verifies all within-directory checks. The `-r1`, `-r2`, and `-r3` field and timing records preserve each alternating repeat. `twenty-retry-accounting.json` records both complete attempts and the kernel's high-water RSS on failure and success.
