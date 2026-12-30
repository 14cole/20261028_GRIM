# R2 · GHOST cylinder coupled to conducting triangular fins

**Allowing current through the root recovered 518 of 518 misses over 3 dB and agreed within 0.431 dB with the nominal whole-body EFIE at all 2,592 samples, although eight screened samples exceeded 0.5 dB against another reference grid.**

[Whole-body reference and qualifications](REFERENCE.md) · [Per-look levels](levels.csv) · [VV and HH counts](summary.csv) · [Depth](depth.csv) · [Modes and failures](modes.csv) · [Current and convergence checks](validation.csv) · [Cost](costs.csv) · [Coupling implementation](coupled.py)

| PEC geometry | 3 GHz | 5 GHz | Blocked root → coupled misses over 3 dB, 3 / 5 GHz | Max absolute difference, 3 / 5 GHz |
|---|---|---|---:|---:|
| One rectangular fin | [Levels](cut_one_3.png) · [Orders](orders_one_3.png) | [Levels](cut_one_5.png) · [Orders](orders_one_5.png) | 116 → 0 / 74 → 0 | 0.288 / 0.431 dB |
| Two swept wings | [Levels](cut_pair_3.png) · [Orders](orders_pair_3.png) | [Levels](cut_pair_5.png) · [Orders](orders_pair_5.png) | 40 → 0 / 28 → 0 | 0.055 / 0.251 dB |
| Four swept fins | [Levels](cut_four_3.png) · [Orders](orders_four_3.png) | [Levels](cut_four_5.png) · [Orders](orders_four_5.png) | 112 → 0 / 148 → 0 | 0.092 / 0.119 dB |

This is a new external Codex experiment using the unchanged GHOST modal operators at c7edff98 and Codex's external triangle kernel. It does not run the PO tab. A closed PEC cylinder along z has 60 mm length and 40 mm diameter. The zero-thickness PEC sheets actually touch it. The three shapes have different root and sweep arrangements on the same body. None of these small problems establishes full-size accuracy or affordability. The prototype uses full-wave coupling in both directions and a shared current constraint. The blocked control keeps mutual fields but sets normal flux on every root edge to zero. It deliberately breaks electrical contact. Its misses are **not** defects in GRIM.

Each frequency and shape has 432 samples, azimuth 0° to 355° by 5°, elevations 0°, 15°, 35° and VV and HH. Depth is below the reference peak of each azimuth cut at that frequency, elevation and polarization. Signed differences are test minus nominal whole-conductor EFIE. The [reference page](REFERENCE.md) defines the geometry, sample order, units and uncertainty screen. The fin mesh and integrals are shared. The body and junction representation are independent. Absolute physical error is unknown.

## Which results survive the checks?

| Case, GHz | Az / el / pol | Reference, dBsm | Root blocked, dBsm | Coupled, dBsm | Coupled Δ, dB | Depth, dB | Reference range, dB |
|---|---|---:|---:|---:|---:|---:|---:|
| Four, 5 | 205° / 35° VV | −30.062 | −52.621 | −30.071 | −0.008 | 6.755 | 0.081 |
| Pair, 5 | 355° / 35° HH | −39.190 | −36.436 | −38.938 | +0.251 | 16.328 | 0.206 |
| One, 5 | 315° / 35° HH | −47.304 | −40.265 | −47.735 | −0.431 | 21.681 | 0.486 |
| One, 5 | 190° / 35° HH | −35.810 | −35.839 | −35.602 | +0.207 | 10.186 | 0.167 |

* The four-way 3D spread is at most 0.5 dB at 2,577 samples. All 1,281 screened VV and 1,296 screened HH pass 0.5 dB against nominal. Against **each** of the four meshes, 1,279 VV and 1,290 HH pass. The remaining eight are all single-fin 5 GHz. The worst difference from any of the four at a screened look is 0.924 dB. Counting the 15 unscreened VV looks separately, all 15 pass against nominal and none against every mesh.
* The 503 screened recoveries over 3 dB include 187 VV and 316 HH. The blocked control also missed all 15 unscreened cases. The two swept configurations together recover 328 of 1,728. In the 0–10, 10–20 and 20–30 dB bands the blocked counts are 411/2,391, 101/195 and 6/6. Coupling leaves zero over 3 dB throughout. There are no samples deeper than 30 dB on these cuts. No losses at 3 dB. Absolute errors increased at 46 samples, by up to 0.1775 dB at the last row above.
* The bare shell with the added current basis misses 820. That basis also changes the bare result by up to 0.015 dB versus ordinary GHOST here. Both the blocked and connected solutions use the **same** enriched shell. Any short-piece comparison using plain GHOST can have a different bare count.

![One fin at 5 GHz with and without current transfer](cut_one_5.png)

## Constructing the junction

1. The fin interior uses ordinary RWGs. At each root edge of length Δz the half RWG has unit outward integrated flux. Its area divergence integrates to +1. There is a boundary line term of −1 when extending the fin current by zero. On the cylinder a positive azimuthal current jump of 1/Δz at the same line cancels the line term. This is a T junction. The two sides of the cylinder also exchange current independently.
2. One convenient lifting is the periodic sawtooth (1/2 − ((φ−φ₀) mod 2π)/(2π))/Δz over that axial interval. Its regular divergence integrates to −1. For angular convention exp(i m φ) define qₘ = exp(−i m φ₀)/(2π Δz) on the interval. A representation in terms of the **total** retained shell current uses the usual modal divergence numerator ∂ₜ(ρ Jₜ) + i m Jφ minus qₘ times the root coefficient. The negative correction also applies to order zero. This enforces the flux bookkeeping in the tested space. A finite Fourier cutoff cannot reproduce a pointwise discontinuity.
3. Give each signed mode one extra azimuthal constant on each of the eight axial root intervals. These functions encircle the cylinder. They are shared across blades at different azimuths. Their jumps across interval ends lie along the boundary, so those jumps add no line charge. Their coefficients can absorb the sawtooth modes qₘ/(i m) for m ≠ 0. This avoids forcing the discontinuous dependence on z into continuous nodal functions. Only the fins use triangles. GHOST supplies the bare-cylinder matrix, pole constraints, modal kernel for nearby pairs and incident RHS. The experiment assembles the additional rows and cross terms outside GRIM.
4. The cylinder has 80 meridian elements. Each mode is factored once for all angles, both polarizations and all fin columns. For bare block Aₘ, mixed block Cₘ, incident column Vₘ and fin block L with root terms, eliminate the body by subtracting Σ C₋ₘᵀ Aₘ⁻¹ Cₘ from L and Σ C₋ₘᵀ Aₘ⁻¹ Vₘ from the fin drive. The receive contraction uses paired signed orders and ordinary transpose. Reapply the reduced drive to the solved fin currents and add the bare complex field. The implementation uses triangular solves throughout. Blade angles enter each mixed block with exp(−i m φ₀). The remaining dense systems have 184 or 552 rows including 8, 16 or 32 root edges.
5. For mixed integrals use five-point meridian and seven-point triangle rules. Rings within a meridian separation of 0.2 times the geometric mean radius use GHOST's graded quadrature. Separated pairs use a uniform angular FFT. The root interval averages split at the nearest axial point with cubic grading and nine Gauss points per nonempty side. A finer test at 5 GHz increases those orders to eight, sixteen and thirteen, respectively, and tightens the fin self and incident rules.

An independent algebraic check shifts the nonzero sawtooth modes into the explicit lifting and rescales the added functions from 1/(2π Δz) to unit amplitude. Over all six problems the order-48 results moved by less than 8 × 10⁻¹² dB and relative root differences were below 1.4 × 10⁻¹². The peak estimated body condition number fell from 6.86 × 10¹⁰ to 4.29 × 10⁷. Relative Schur residuals stayed below 1.1 × 10⁻¹⁴. Rotating the pair or four-fin case by one blade pitch and permuting the corresponding root coefficients agrees to 6 × 10⁻¹⁴ relative or better. These checks test algebra and symmetry.

## What failed and why the current matters

With only continuous body hats, adding more modes sometimes makes the root current much worse. At 5 GHz on the pair with 160 body elements, the order-48 far field agrees within 0.315 dB, yet the relative L2 difference in the vector of individual root fluxes is 89.5%. On one fin the corresponding current discrepancy is 545% and the worst level discrepancy is 4.210 dB. Using an explicit sawtooth alone also gave poor results on the n = 3 pilot. The pulse enrichment provides the missing axial freedom. These are failures of the experimental discretizations.

![Response and flux under body mode refinement](stability.png)

| Highest absolute order | Screened over 0.5 dB | All over 3 dB | Worst level error, dB | Largest relative root error |
|---:|---:|---:|---:|---:|
| 4 | 298 | 4 | 5.783 | 14.87% |
| 8 | 12 | 0 | 2.190 | 7.80% |
| 12 | 4 | 0 | 1.207 | 7.34% |
| 16 | 3 | 0 | 0.810 | 7.11% |
| 24 | 0 | 0 | 0.497 | 6.11% |
| 32 | 0 | 0 | 0.441 | 5.42% |
| 48 | 0 | 0 | 0.431 | 5.19% |
| 64 | 0 | 0 | 0.427 | 5.08% |

At order 48 (97 signed modes), the relative L2 difference against the whole EFIE, aggregated over the 432 samples in each case, was 0.44–0.80% in complex field, 4.52–5.19% in individual root fluxes and 0.24–0.72% after summing each fin's flux. Cancellation can hide local error. Raising the cap to 64 changed levels by up to 0.0324 dB. Doubling the meridian elements changed them by up to 0.0837 dB. Tighter quadrature changed them by up to 0.0342 dB at 5 GHz. The coarser n = 3 trial with 60 meridian elements differed by up to 0.684 dB. The order sweep is evidence for these targets only.

## Cost and repeat

The scaled, explicit order-48 run required 119.89 elapsed seconds (116.79 CPU) over six cold systems, versus 227.64 elapsed seconds for the nominal 3D solves. Peak process RSS was 661.3 vs 2,383.1 MiB. A single coupled system took 16.16–25.91 seconds. These are shared-host timings with one solver worker. Coupled timings include computing the blocked and bare controls and lower-order partial results. The controls share assembly with the connected result and have no separate cold timing. The 64-order study allocated its full tables before evaluating lower orders. For the 48-order cost we therefore use a separate run capped at 48. There is no cross-design caching. This prototype still forms dense mixed tables and a dense fin system. No 32 or 64 GB vehicle limit follows from these small tests.

Run `bash PO_REVIEW_4/R2/run.sh --all` from the review checkout. Omit `--all` to reuse the saved 3D fields. Use `python -B PO_REVIEW_4/R2/score.py` to recompute all scores and plots from saved arrays. Dependencies are those on the [reference page](REFERENCE.md) plus the GRIM Python environment. Filenames encode case, n, GHz, meridian elements divided by ten, mode cap and optional variants. Each coupled NPZ stores amplitudes, blocked control (`free`), bare response and per-edge flux versus the saved absolute orders. The `pulse` runs use the extra azimuthal functions. The `lift` flag selects the explicit jump, `scale` rescales pulse coefficients and `fine` increases quadrature.
