# R2 · Whole-conductor reference for fin-root tests

**Two 3D meshes with both diagonal choices span at most 0.5 dB at 2,577 of 2,592 samples. All 15 larger spreads occur in single-fin VV at 5 GHz.**

[Every level and signed difference](reference.csv) · [By depth and polarization](ref_depth.csv) · [Resource and matrix checks](direct_cost.csv) · [Additional controls](ref_controls.csv) · [Geometry and flux constraints](fixtures.py) · [Solver](direct.py)

| Geometry | 3 GHz levels and differences | 5 GHz levels and differences | Screened / total | Worst spread, dB |
|---|---|---|---:|---:|
| One rectangular fin | [VV and HH](ref_one_3.png) | [VV and HH](ref_one_5.png) | 849 / 864 | 0.997 |
| Two swept wings | [VV and HH](ref_pair_3.png) | [VV and HH](ref_pair_5.png) | 864 / 864 | 0.466 |
| Four swept fins | [VV and HH](ref_four_3.png) | [VV and HH](ref_four_5.png) | 864 / 864 | 0.269 |

Codex built the external comparison for GRIM c7edff98. The whole-conductor solution uses the [earlier Codex triangle kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). It shares the triangular fin kernel and geometry with the coupling trial. It uses no GHOST body operators or angular expansion. All references are numerical, with no measurement or certified error bound.

## Targets and data

A flat-ended PEC cylinder has radius 20 mm, length 60 mm, and axis z centered on the origin. Every blade is a radial PEC sheet of zero thickness, with a 20 mm axial root touching the wall. There is no intervening gap, dielectric or double skin. These are electrically small connection tests. The two swept cases check transfer beyond the one-fin development case on the same cylinder.

| Case | Blade azimuths | Span, mm | Root z, mm | Tip z, mm |
|---|---|---:|---|---|
| one | 0° | 20 | −10 to 10 | −10 to 10 |
| pair | 30°, 210° | 30 | −10 to 10 | −19 to −5 |
| four | 0°, 90°, 180°, 270° | 15 | −20 to 0 | −21 to −9 |

At each of 3 and 5 GHz use azimuths 0° through 355° in steps of 5° from +x toward +y. Elevations 0°, 15° and 35° increase up from the waterline. Each case has 72 × 3 × 2 monostatic samples at each frequency, VV then HH. Repeated looks related by rotation are counted as sampled, with no claim of statistical independence. Each NPZ contains complex co-polar amplitudes in meters in that axis order and the integrated root coefficients with root edge first, sorted by blade then increasing z. Level is 10 log₁₀(4π |F|²) dBsm. Depth is relative to the nominal peak of each azimuth cut, separately by shape, GHz, elevation and polarization.

## How current crosses the root

The full 3D electric field integral equation (EFIE) uses a Galerkin discretization on the entire conductor and complex double precision LU. A half Rao–Wilton–Glisson (RWG) basis on triangle area A with opposite vertex v is (x − v)/(2A). Its integrated outward flux is one. Each ordinary edge takes equal and opposite coefficients. Each free edge has zero normal current. A root edge touches two cylinder triangles and a fin triangle. It receives two independent combinations, (1, −1, 0) and (−1, 0, 1). Each has zero net outgoing flux. The latter transfers current from the fin to the body. Contributions from all three incident triangles enter both the operator and excitation. The transformation also reduces the radiation test. For the stored coefficients the common factor i k η has been absorbed into the current. The receive contraction uses the transpose without conjugation.

For mesh n the body has 12n sides, 6n axial intervals and 2n rings per end. Each sheet has 2n axial intervals and roughly n per 10 mm span. The reference is n = 4 with ordinary diagonals. There are 3,872 triangles and 5,800 unknowns for one fin, or 4,128 and 6,168 for either swept case. The n = 3 meshes have 2,160, 2,304 and 2,280 triangles respectively. Reversing splits reverses every quadrilateral diagonal on the body, ends and fins together. The four-way spread uses both diagonal choices at n = 3 and 4. The n = 2 solutions are diagnostic only. Correlated EFIE, quadrature and geometry errors can survive this screen.

| Case, GHz | Az / el / pol | n = 4, dBsm | n = 3, dBsm | n = 3 minus n = 4, dB | Depth, dB | Four-way range, dB |
|---|---|---:|---:|---:|---:|---:|
| One, 5 | 0° / 35° VV | −45.344 | −46.046 | −0.701 | 15.676 | 0.997 |
| Pair, 3 | 130° / 0° HH | −32.188 | −32.513 | −0.324 | 15.045 | 0.466 |
| Four, 3 | 45° / 0° HH | −23.465 | −23.643 | −0.178 | 2.245 | 0.269 |

Zero four-way spreads exceeded 3 dB. At depths of 0–10, 10–20 and 20–30 dB the counts passing 0.5 dB are 2,387/2,391, 184/195 and 6/6. There were no deeper samples. The extra n = 5 (6,080 triangles, 9,110 unknowns) run for one fin at 5 GHz differed from nominal by up to 0.391 dB. It does not change the screen. Swapping which cylinder half balances the root at n = 2, 3 GHz changed levels by less than 5 × 10⁻¹³ dB. Increasing quadrature on that same mesh moved them by up to 0.00679 dB. The n = 4 relative solve residuals are below 6.2 × 10⁻¹⁵ and the largest 1-norm condition estimate is 44,139. These checks concern algebra and discretization. Physical validation remains open.

## Reproduce

Run `bash PO_REVIEW_4/R2/reference.sh` from the review checkout with Git, g++, NumPy, SciPy, Matplotlib 3.7+ and pandas on Linux. The script obtains the pinned external kernels if needed, builds them in scratch space and runs all 33 jobs. Rebuild just the summaries and plots with `python -B PO_REVIEW_4/R2/reference.py`. On the shared 4-core host one single-worker nominal job took 33.5 to 43.1 seconds with up to 2,383.1 MiB process peak. Measured runs sometimes shared a process with earlier cases. RSS is the process high-water mark. Each timing includes mesh generation, all excitations, factorization, radiation and residual check. It excludes interpreter startup and file output.

![Whole-body refinement at the largest range](ref_one_5.png)
