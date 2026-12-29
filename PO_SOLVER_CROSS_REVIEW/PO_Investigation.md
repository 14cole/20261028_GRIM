# GRIM PO Solver · Independent accuracy and performance investigation

**14cole/20261028_GRIM** · branch `claude/dazzling-clarke-601v96` · commit `91c53fe8c1774ec8b623cfed70f16566618f332d`

## Decision

1. **Use the tab for screening. Require corroboration before ranking geometry changes.** At 3 GHz the hybrid predicted the wrong direction for 14 of 63 clear changes between four fins and two wings. Even with four identical fins and only the tip offset changed, it reversed 3 of 60. A geometry difference can be wrong even if the two plots look plausible.
2. **Keep the round-body option. Invest next in the interaction with the appendages and cavities.** The hybrid met 3 dB on 224 smooth capsule samples. It missed 54 of the 136 sufficiently stable four-fin samples at 3 GHz. A separate test that substituted an independently solved bare body also left large errors.
3. **Protect the input geometry before spending more CPU on it.** One triangular material block removed the rest of a solid face. Duplicate names could coat two blocks with one selection. Reopening settings could change meters to inches. All three defects changed levels by more than 3 dB. For speed, the most useful measured opportunities are shared work on unchanged meshes, exact matching of round-body solves and the triangle integration kernel.

**Limits of this investigation.** The supplied finned Exodus rocket has no independent absolute field reference here. The new 3D reference covers closed conducting 0.64 m calibration bodies at 1 and 3 GHz. Tests through 10 GHz on finned vehicles include consistency, sampling, reflection depth, runtime and memory. Their physical accuracy above 3 GHz remains open. Side pockets and a recessed, open mouth with a closed back are simplified metal boundaries. No live plume, hot gas, plasma, engine hardware, through-flow intake, radome, penetrable wing or measured multilayer was solved. No range data was available. Offscreen Linux Qt tests cannot establish interactive rendering quality on other systems. All experiments were outside the pinned checkout.

The package includes an offline [look viewer](core/PO_looks.html), [absolute levels](core/absolute.csv), [paired changes](core/contrasts.csv), [method comparisons](core/study.csv), [rerun instructions](core/README.md), [round-body tests](round/ROUND_VALIDATION.md), [material and memory experiments](reuse/README.md), [geometry and workflow findings](ops/REPORT.md), and the initial [cross-review archive](PO_SOLVER_CROSS_REVIEW.zip). The initial archive contains the separate 360° rocket study, derivations, original per-look tables and scripts. The new experiments extend that review with non-axisymmetric full-wave checks. All problem locations below refer to this single revision.

## How to read the tests

A look is a mesh azimuth from +x toward +y and an elevation up from the waterline. A sample is one look, frequency and polarization. The 3D grid has azimuths 0, 15, 35, 55, 75, 85, 90, 100, 125, 155, 180, 210, 240, 260, 270, 280, 300 and 330°, each at 0, 15, 30 and 60°. That gives 144 VV and HH samples together and 72 VH samples per model and frequency. These are discrete tests. They are neither independent random draws nor a continuous angular guarantee.

I used 10 log₁₀(4π|F|²) dBsm with F in meters. Signed error is calculated level minus reference. Depth is a positive distance below the sampled peak. An error exactly equal to 3 dB passes. Each absolute row includes the two finest available reference levels, the signed error, reference and test depths, absolute complex error and wrapped phase difference. A **screened** row changed by at most 0.5 dB at the last reference refinement. This empirical screen is a choice for this study. The remaining change is an uncertainty indicator and cannot bound systematic error. A second count in `summary.csv` requires the error to exceed 3 dB plus the last change. All rows, including numerical nulls and excluded cases, are retained. See the three `*_over3.csv` extracts. Use complex error at a null where a dB ratio or phase can be meaningless.

### Independent references

I built all three electromagnetic references outside GRIM. The Mie series uses Riccati–Bessel functions and outgoing second-kind Hankel functions for the exp(+iωt) convention. Orders 55 and 80 agreed to displayed precision in the initial 50 mm sphere checks. Before relying on GHOST, I checked its refined sphere solution against Mie. The maximum discrepancy was 0.00267 dB on metal and 0.00172 dB on an impedance sphere for the sampled channels. GHOST is part of the implementation under test.

For smooth bodies I used an independent full-wave method of auxiliary sources. Interior rings of electric dipoles enforce the boundary on the meridian in azimuthal Fourier modes. On two sphere boundary conditions its refined result was within 10⁻¹² dB of Mie in the sampled tests. The last capsule refinement moved results by at most 0.0065 dB. [Round-body details](round/ROUND_VALIDATION.md) give source refinement, frequencies, masking and per-channel results.

For non-axisymmetric models I wrote a separate three-dimensional electric field integral equation solver with Galerkin Rao–Wilton–Glisson basis functions on closed perfect electric conductors. The solver uses unit edge flux. With wave number k and separation R, the matrix integrates the dot product of the two basis functions minus the product of their surface divergences divided by k², against exp(−ikR)/(4πR). The singular 1/R inner integral uses edge logarithms and the triangle solid angle. Solving for two polarizations per direction shares a factorization. The reciprocal far-field contraction is −VᵀZ⁻¹V/(4π) in this normalization. The reference uses the original Cartesian coordinates and a separately computed radar basis. See `core/independent.py`, `kernel.cpp`, `cyclic.py` and `orbit.cpp`.

| Reference check | Coarse | Intermediate | Fine |
|---|---:|---:|---:|
| 50 mm radius PEC sphere at 1 GHz, worst co-polar difference from Mie | 0.394 dB | 0.091 dB | 0.022 dB |
| Same sphere at 3 GHz | 2.528 dB | 0.659 dB | 0.162 dB |
| Sphere triangles | 80 | 320 | 1,280 |

The sphere test used 18 directions before applying this solver to vehicles. On the four-fin shape increasing quadrature orders at fixed resolution changed co-polar levels by at most 0.00172 dB at 1 GHz, n=2, and 0.0537 dB at 3 GHz, n=3. The latter also increased excitation quadrature. The last *mesh* refinement on that shape changed the median, 90th percentile and worst co-polar level by 0.023, 0.110 and 0.362 dB at 1 GHz and 0.031, 0.345 and 1.267 dB at 3 GHz. Eight 3 GHz rows failed the 0.5 dB screen. With a tighter 0.1 dB screen, PO still missed 45/109 and hybrid 38/109 at 3 GHz. Dense integral equations can be sensitive to internal resonances. Convergence and Mie checks do not rule out every such error.

## A1 · Absolute accuracy on a family of metal shapes

**High impact. Confirmed discrepancies against the numerical reference.** The tab went through `GRIM_Backend/po/calculation/mesh_estimate.py` lines 1491–1516 and 1554–1646 and the actual saved fields. The 16-sided fixed surface has radius 48 mm, a conical end, cylindrical tube and tapered tail. Each refinement divides the same planar patches and preserves the boundary. The solver can infer a smooth cylinder from facets. That interpretation is a possible contribution to discrepancies with an explicitly faceted reference. All eight models have paired edges, consistent winding, positive volume and Euler characteristic two. See `core/models.py` and `geometry.log`.

The four-fin shape has a 120 mm root chord, 72 mm extension, 0.68 taper and a −22 mm axial tip offset. The straight variant removes the offset alone. The wing version has two panels with 200 mm root chord, 125 mm extension, 0.56 taper and −55 mm offset. Side openings are 80 mm long, about 18.7 mm wide and 33 mm deep. The position shifts 120 mm along the tube. The axial mouth is 26 mm in radius and 70 mm deep. All appendages have finite thickness. These are synthetic stress tests. At 1 GHz the length is 2.13 wavelengths and GRIM warns. At 3 GHz it is 6.40 wavelengths, and the tested runs had no small-body warning. The 48 mm radius is still only 0.48 wavelength at 3 GHz.

Each row shows screened VV/HH samples out of 144. Counts of misses and the 90th percentile of absolute error use the screened subset. The final column is the last reference refinement's 90th percentile over all 144 samples.

| Model | GHz | Screened | PO misses | Hybrid misses | PO / hybrid 90th percentile error, dB | Reference change, dB |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 1 | 142 | 74 | 0 | 12.39 / 0.36 | 0.16 |
| Four fins | 1 | 144 | 92 | 70 | 10.90 / 11.25 | 0.11 |
| Straight | 1 | 137 | 86 | 73 | 15.98 / 10.40 | 0.42 |
| Two wings | 1 | 135 | 86 | 68 | 9.79 / 8.07 | 0.25 |
| Forward pocket | 1 | 127 | 80 | 78 | 11.98 / 11.05 | 0.53 |
| Aft pocket | 1 | 129 | 78 | 68 | 11.07 / 9.82 | 0.52 |
| Tail recess | 1 | 144 | 86 | 73 | 10.49 / 11.15 | 0.12 |
| Forward pocket and recess | 1 | 127 | 74 | 68 | 11.69 / 11.02 | 0.54 |
| Four fins | 3 | 136 | 60 | 54 | 10.85 / 7.75 | 0.35 |
| Straight | 3 | 141 | 68 | 51 | 6.99 / 6.90 | 0.23 |
| Two wings | 3 | 128 | 49 | 32 | 10.46 / 9.00 | 0.54 |
| Forward pocket | 3 | 123 | 51 | 46 | 7.16 / 7.04 | 0.87 |
| Aft pocket | 3 | 120 | 48 | 43 | 9.08 / 7.03 | 0.91 |
| Tail recess | 3 | 132 | 68 | 51 | 10.47 / 7.26 | 0.37 |

Across the six 3 GHz cases, 780/864 co-polar samples passed the reference screen. PO missed 344 and hybrid 277. The 1 GHz set has a different mix of models, so the totals cannot establish a frequency trend. On the four-fin 3 GHz case, 43 of the 60 PO misses were low and 17 high. In hybrid, 35 were low and 19 high. A fixed offset cannot correct this. For the same case all 7 screened VH samples between 10 and 20 dB below peak missed in both modes. Overall the screened VH misses were 43/48 and 41/48. A further 24 VH samples failed the reference screen.

| Four-fin example | GHz | Az/el | Pol | Reference dBsm | Below peak dB | PO or hybrid dBsm | Error dB | Reference movement dB |
|---|---:|---|---|---:|---:|---:|---:|---:|
| PO | 1 | 90/30 | VV | −4.83 | 2.29 | −35.51 | −30.68 | 0.012 |
| PO | 3 | 100/0 | VV | −16.42 | 16.24 | −34.65 | −18.24 | 0.021 |
| Hybrid | 3 | 155/30 | HH | −10.05 | 9.88 | −15.13 | −5.08 | 0.002 |
| Hybrid | 3 | 90/15 | HH | −16.10 | 15.93 | −29.16 | −13.07 | 0.010 |
| Hybrid | 3 | 15/15 | VH | −22.48 | 22.31 | −34.54 | −12.06 | 0.034 |

## A2 · Can the solver rank model changes?

**High impact. Confirmed reversals.** I subtracted dB levels only after each complete coherent solve. I used the finest common reference resolution for each pair and required both levels and their difference to move at most 0.5 dB. A reversal is an opposite estimated sign when the reference change exceeds 3 dB in magnitude. A spurious change is a predicted shift greater than 3 dB when the reference shift is below 1 dB. The latter is a subset of screened rows, and the discrepancy itself need not exceed 3 dB. A reversal can involve a small predicted value. See [all paired changes](core/contrasts.csv).

| 3 GHz model change | Screened | Change error over 3 dB, PO / hybrid | Reference changes over 3 dB | Wrong sign, PO / hybrid | Spurious, PO / hybrid |
|---|---:|---:|---:|---:|---:|
| Remove four fin tip offsets | 134 | 48 / 39 | 60 | 8 / 3 | 6 / 3 |
| Four fins to two wings | 107 | 59 / 51 | 63 | 17 / 14 | 8 / 10 |
| Add forward pocket | 116 | 21 / 17 | 6 | 1 / 1 | 8 / 6 |
| Move pocket aft | 119 | 13 / 12 | 9 | 2 / 3 | 8 / 6 |
| Add recessed tail | 129 | 18 / 3 | 18 | 7 / 1 | 8 / 0 |

The four-to-two comparison changes several properties at once. The fixed-count offset change is the cleaner test. At 240/15 VV the two reference levels were −35.20 and −27.21 dBsm, 35.02 and 27.09 dB below their respective peaks. The reference change was **+7.98 dB** and hybrid predicted **−4.88 dB**. The last reference change in this difference was 0.00018 dB, with the two absolute levels each moving about 0.081 dB.

For four fins to two wings at 90/15 HH the change was **−11.76 dB** against **+7.98 dB** hybrid. Reference levels were 15.91 and 28.83 dB below peak. Moving the pocket aft at 85/15 HH gave **−0.51 dB** against **−16.93 dB** PO, depths 17.37 and 17.87 dB. At 1 GHz, 100/30 VV the same move produced **−0.18 dB** against **−15.80 dB** PO at depths of only 3.12 and 3.29 dB. Adding the recessed tail at 3 GHz, 300/15 VV produced **+16.67 dB** against **−13.06 dB** PO, depths 35.13 and 18.53 dB. The hybrid helped considerably on this last family. It still predicted +5.44 dB where the reference change was +16.57 dB at 240/15 VV.

The side openings have a narrow dimension well below a wavelength. For scale only, a uniform, closed-wall rectangular guide 80 mm wide has a first ideal mode cutoff around 1.87 GHz. The analogous circular guide of radius 26 mm has a first cutoff around 3.38 GHz. These follow from c/(2a) and 1.841c/(2πr). The finite, blind and partly polygonal cavities differ from those ideal guides. A ray count cannot establish the strength of aperture fields, evanescent modes or standing waves near a cutoff. A real inlet or exhaust study needs its actual mouth, wall thickness, path and termination.

## A3 · Which physics and numerical choices matter?

The following lines are in `GRIM_Backend/po/calculation`. M means `mesh_estimate.py`, R means `round_body.py`, and C means `coated_skin.py`. The initial cross-review includes the derivations and separate exercises, including `bench.py`, `more.py`, `checks.py`, `lip.py`, `isolate.py`, `invariance.py` and `hit.py`. New scripts in `core` use default tab behavior except where explicitly isolating a term or numerical setting.

**Surface and polarization.** M 662–679, 1145–1156, 1186–1241 and 1619–1622. With direction d toward the radar, both illuminating and returning phase contribute exp(+ik d·r). Illuminated PEC current 2n×H gives the co-polar amplitude −ik/(2π) times the integral of (n·d) exp(2ik d·r) over visible faces. Direct integration over a triangle yields the divided difference and the small-argument series implemented here. I found no global sign, factor-of-two or basis reversal. The two-sided Jones change of basis agrees with the CAD mapping in GHOST `assembly/fields.py` 3260–3298. Exposing the two raw cross terms before their reciprocal average would help isolate propagation errors. The exact smooth-sphere PO value was −21.7152 dBsm at 1 GHz for 50 mm radius, while a fine mesh gave −21.7156 and Mie gave −15.4304. That is a demonstrated physical-optics limitation after convergence to the PO integral.

**Edges, fillets and steps.** M 474–515, 605–641, 682–697, 1051–1077, 1158–1184 and `small_roundings.py` 485–647. Restoring the planar PO term to the code's fringe term agreed with my analytic PEC half-plane and right-angle wedge diffraction coefficients within 4.1 × 10⁻¹⁵ away from poles. Removing planar contributions is necessary to avoid counting them twice. This does not validate truncating the edge, treating skew incidence, joining corners or blending unresolved radii. A 1 mm radius strip at 1 GHz, 0/0 VV shifted 20.31 dB between 8 and 64 semicircle segments. A 32 to 64 refinement moved the sampled set by at most 0.89 dB. Monitor dihedral classification, tangent direction and integrated effective edge strength across remeshes. Chord error alone misses the effect. Validate rounded transitions on independent fields before changing the fade or extrapolating a fitted constant to other sizes.

**Visibility and reflected rays.** M 746–944 and `tools/GHOST/ghost_backend/geometry/occlusion.py` 385–417. Against a separately coded brute-force intersection test, 200 rays gave 177 hits, no classification differences and a worst distance error of 8.9 × 10⁻¹⁶ m on either ray path. Grouping nearby pieces and representing a partly visible footprint by a point still introduce sampling error. The reflection direction follows q−2(q·n)n. Differentiating this map transports the tube, and conservation of flux gives the square-root projected area ratio. At 45° an orthogonal metal corner matched the double-reflected aperture field with opposite VV and HH signs within 2 × 10⁻¹⁵ m. A separate 60° corner put 16,640 reflected locations 1.5 μm off their receiving plane because the biased ray start was omitted in reconstruction. The resulting level error is unknown. Re-intersect the selected plane with the physical ray and use the same distance in the path, with a grazing test. Caustics, tube splitting and multiple diffractions remain open.

**Impedance.** C 14–89 and 118–255. For normalized impedance z and incidence cosine μ the TE and TM factors relative to PEC are (1−zμ)/(1+zμ) and (μ−z)/(μ+z). A rectangular transform with these factors matched the complex result within 3.4 × 10⁻¹⁵ m at the tested angles. The implementation floors a zero CSV to 0.0001 normalized. A two-sided plate at 1 GHz, 0/0.01 VV changed from −18.96 to −32.35 dBsm, 35.98 and 49.37 dB below peak. Exact zero needs an explicit PEC limit on facets, wedges and reflections. Equal-impedance flat seams left a small coefficient around 0.000176. No 3 dB consequence was shown for that seam. Keep finite, genuinely nonzero impedances distinct. A local scalar impedance cannot by itself validate angle-dependent multilayers, polarization anisotropy or fields transmitted through a dielectric part.

**Round-body replacement.** M 1491–1516 and R 735–810. The intended field is G(B) + P(whole) − P(B). This replaces the round field coherently while retaining only the PO estimate of how the rest of the geometry changes that field. The signs and phase restoration held in the controls. On short metal, short coated and long metal capsules, respectively, the number of misses was 18/84, 23/84 and 8/56 in PO, all at 1 GHz. The actual hybrid had zero in all three, maximum error 0.389 dB, and 95th percentile 0.060 dB versus 9.803 in PO. Maximum absolute phase error fell from 166.85° to 2.27°. The longest capsule was already five wavelengths long at 1 GHz. A length-only rule misses radius effects.

I tested a different replacement with a known bare shape in `study.py`. For each complex channel I used independent EFIE(plain) + PO(four) − PO(plain) at 1 GHz. The four-fin count stayed at **70/144 misses**, compared with 70 in the actual hybrid and 92 in PO. The two sets of errors need not coincide. Further refinement of GHOST's isolated body alone cannot fix that experiment. Test coupling by solving the body and appendages together on benchmark cases. If a local correction is introduced later, subtract exactly the approximate field it replaces, use consistent material boundaries and include return interaction from the surrounding body. Merely adding the isolated RCS of a fin loses phase and mutual excitation.

### Controlled component tests

`core/components.py` used the 608-triangle four-fin surface on one sweep of 1, 3, 5 and 10 GHz. The surface, edge and bounce terms recombined to within 1.12 × 10⁻¹⁶ m. The default result agreed exactly with the separate internal mode harness. The higher density increased surface pieces from 24,824 to 98,680, visibility rays from 19,903 to 79,674 and starting tubes from 14,384 to 40,540.

| Terms retained | 1 GHz misses / 144 | 3 GHz misses / 136 |
|---|---:|---:|
| Surface | 110 | 89 |
| Surface + edge | 102 | 64 |
| Surface + reflections | 108 | 84 |
| All | 92 | 60 |
| All with higher sampling density | 94 | 59 |
| All after splitting each input triangle into four on the same surface | 96 | 61 |

Field computation at the higher density cost 14.67 versus 8.50 CPU seconds for the whole four-frequency group in this trial. The 3 GHz median error fell from 2.40 to 2.11 dB. Neither uniform refinement fixed the 3 dB problem. Keep edge and reflection terms. Adaptive refinement should prioritize mixed visibility, changes of landing face, competing paths and cancellation. Test the complex field after each refinement at the same looks. A smaller mesh change is evidence of numerical stability only.

### Reflection depth

The following counts compare truncated and default PO on the same frequency group. They measure sensitivity to truncation, without treating the default as a Maxwell reference. Each cell gives the number of VV/HH differences over 3 dB out of 144 at 1 / 3 / 5 / 10 GHz, respectively.

| Shape | One versus up to 50 | Two versus up to 50 | Largest bounce count | One / two / default CPU seconds |
|---|---|---|---:|---:|
| Four fins | 19 / 13 / 19 / 31 | 1 / 0 / 0 / 0 | 3 | 3.25 / 6.88 / 8.90 |
| Two wings | 2 / 18 / 25 / 33 | 0 / 0 / 0 / 0 | 3 | 3.45 / 8.71 / 8.57 |
| Tail recess | 21 / 21 / 21 / 38 | 1 / 4 / 2 / 17 | 50 | 2.81 / 11.68 / 25.04 |

At 10 GHz, 240/60 VV the recess gave −27.49 dBsm for two versus −36.24 for the full limit, 41.93 dB below the full sweep peak. The maximum geometric fraction left after two was 3.62% on this fixture. A remaining-area percentage cannot bound coherent error in a weak channel. A flat two-bounce policy had negligible speed advantage on the wing test and large level risk on the recessed tail. Use the existing default when comparing these variants. The result at 50 hits does not certify a converged cavity solution.

## A4 · Numerical repeatability and data integrity

**Confirmed software defects or sensitivities.** These tests have exact geometry, bookkeeping or physical invariance expectations. Where the expectation is equality, neither of the two electromagnetic predictions is assumed to be the true level.

- **Coordinates and subdivision.** On the supplied 3,664-triangle rocket, translating by (1,2,3) m altered 21/378 channels by over 3 dB, including −27.26 dB for 5 GHz 60/0 VV. Rotating graphically identical geometry and the basis together by 33° changed 10 GHz HH by −16.64 dB at 222/60 → 255/60. Planar subdivision shifted VV by −15.40 dB at 310/60. The new `translate12.py` centered on the box midpoint, rounded local coordinates to 12 decimals in meters and restored exp(2ik d·center). Translation discrepancies fell to zero over 3 dB, worst 1.43 × 10⁻¹⁴ dB. However, this treatment also moved nine values by over 3 dB relative to the old unshifted solve. At 11 decimals, the two local meshes still differed in some last digits and 16 channels changed relative to the original. The experiment supports stable local arithmetic. It does not establish that fixed decimal snapping is safe or physically correct. Use invariant scales, stable tie handling and topology checks. Preserve the phase origin without adding an orientation control.
- **Band dependence.** M 795–846. Adding 10 GHz changed a 5 GHz 60/0 VV result from −50.09 to −57.26 dBsm, 67.76 and 74.93 dB below the sweep peak. Tube splitting uses the highest k in the group. This is a numerical batching effect. A production fix should give each frequency its own convergence decision. A short-term memory optimization can reproduce today's full-band scheduling exactly. These are separate acceptance tests.
- **360° check.** The original `rocket.csv` includes bare and example coatings at every integer azimuth, elevations 0/15/30/65 and 1/3/6/10 GHz. At zero elevation the triangle and label multiset has an exact 180° rotational symmetry about y. Across 179 valid pairs per frequency, the bare co-polar check had two misses at 10 GHz. Coated VH had 65 misses across the band. Winding reversal of a closed mesh preserved the fields. Coarser curved surfaces and sliver remeshing on a separate stepped, open-recess vehicle did not always agree.
- **Mesh and materials.** `geometry/exodus.py` 142–168, 202–205 and 239–255. A TRISHELL3 patch tagging half of a HEX8 top removed 0.030 m² and left three unmatched edges. At 10 GHz 0/90 VV the change was 17.112 → 11.181 dBsm, within 0.043 dB of the original peak. Splitting along the matching diagonal recovered area, ownership and a closed boundary for four tested corner choices. Worst difference was 0.00000384 dB on 32 controls. Reject ambiguous overlaps until ownership is defined. In another file, labels “fin”, “fin”, “fin (1)” made two blocks share the same visible key. The selected coated area doubled and VV shifted −6.02 dB. Key materials by unique block identity and verify mappings after re-export.
- **Run integrity.** Saved m, mm and ft settings could resume in inches. A 10 GHz reference plate shifted −63.81 dB for m. Canonicalizing new results restored all nine tested inputs. A coating edit preserving size and modification time evaded the queue check and the two tables produced a 14.18 dB difference. Two same-name writers both reported success and only one file survived. Exclusive new-file publication preserved both in a forced race. Snapshot inputs, check digests and distinguish explicit replacements from new files. The earlier injected disk-full tests preserved the existing file when both destinations failed. A cancel at 96% preserved it, while a request from the 99% callback came too late.
- **Window and transfer.** The stepped sleeve timing probe reused a 17-column array in a one-frequency trial. It reported an unusable mesh even though a direct solve succeeded. Fixing the trial restored all four timing modes. The real Qt workflow solved two runs, canceled a third and transferred to Plotting. Assembly could receive a checked run absent from the active plot, or a same-name mesh with a different digest. Restrict transfer to the visible result and verified surface. Show boundary loops, block areas and actual dimensions in preflight. Keep PO responsible for solving, Assembly file-based, the mesh axes fixed, material colors intact and the existing plot and percent conventions.

The [operations appendix](ops/REPORT.md) provides P-OPS1 through P-OPS11, exact scripts, line numbers, failure conditions and prototype limitations. The earlier P1 through P13 in the cross-review archive include the per-look invariance tests and the original method-document comparison.

## A5 · Runtime, memory and measured improvements

Linux, four-CPU quota, one solver worker and single-thread BLAS for these benchmarks. Timings varied on the shared host. CPU and elapsed times are distinguished below. Stages overlap and the separate ratios must not be multiplied. Each result is a prototype measurement for its stated workload.

**Where time goes.** On the supplied rocket with 24 looks and 12 frequencies, a serial profile spent 3.182 of 5.397 s in reflected fields and 2.277 s in triangle phase integration, including calls inside reflection. The next-hit and propagation routine used 1.640 s, of which nearest-hit queries used 0.678 s. On convex spheres phase evaluation used 0.765/1.174 s for 528 triangles and 1.156/1.343 s for 36,480 triangles. On the large smooth capsule tests the independent round-body dispatch took 19.65, 66.39 and 106.11 elapsed seconds for the short metal, short coated and long metal cases. Extraction alone took 9.85, 14.04 and 13.84 s. These profiles favor different improvements for different workloads.

| Experiment | Before → after | Effect | Numerical check or cost |
|---|---:|---:|---|
| Four material combinations on one rocket mesh, 42 looks × 4 frequencies each, all reflections | 27.42 → 11.94 CPU s | 2.30× | All 2,016 complex amplitudes and bounce diagnostics identical. Peak RSS 219.3 → 190.5 MiB |
| Exact match of GHOST call for repeated rocket fin-material changes, 14 looks at 1 GHz | 40.12 → 16.83 median elapsed s | 2.38× | All 42 complex outputs identical. Median CPU 18.26 → 7.26 s. Nose material change invalidated reuse |
| Fused triangle phase kernel on 528 / 36,480 triangles and the rocket | 1.287 → 0.907 / 1.461 → 0.664 / 4.076 → 2.761 elapsed s | 1.42× / 2.20× / 1.48× | Maximum complex change 7.45 × 10⁻¹⁶ m. Peak processes 102.6 / 172.3 / 191.3 MiB |
| Coating table in 32-frequency slices, 52-face hull, 128 frequencies | 22.97 → 5.74 MiB live table | 75% smaller | Peak RSS 153.3 → 111.5 MiB. CPU 19.09 → 21.82 s. 768 complex entries identical |
| Survey timing for selected mode only | 15.67 → 7.02 CPU s | 2.23× | Same displayed mesh information. Other modes need later trials |
| One coating validation per unique file within a settings check | 183.59 → 4.31 ms | 42.56× | Identical 32-block settings. Only the settings step is measured |
| Load saved levels in slices, 360 × 15 × 101 × 3 | 0.485 → 0.350 CPU s | 1.38× | Traced peak 80.25 → 41.10 MB, including exact agreement at zero power |

**Reuse only proven invariants.** The material experiment kept the same boundaries, per-face material classes, geometry, sweep and scheduling. Replay reused geometry and phase data for four looks at a time and reevaluated the material-dependent fields. It verified 5,190 calls and retained at most 5.25 MiB of numeric payload in the group. The baseline and replay are single trials. Setup-only sharing did not demonstrate a reliable speedup. The GHOST test cached only the final dispatch by its actual inputs. It reran both PO terms, body extraction and all transformations. Including the first cache fill reduced the first two-variant speedup to 1.45×. See [timings](reuse/timings.csv) and [cache repeats](round/cache_repeat.csv). Changing fins, moving an inlet, remeshing or changing coating boundaries requires rebuilding affected geometry records. Even a nominally unchanged body can extract to a different meridian. Never use filename equality or a common nominal diameter as a cache key.

**Budget the whole computation.** One allowed 100,000-frequency case requests a 40 × 147 × 100,000 × 2 complex128 table, exactly 18,816,000,000 bytes for one material pair. The allocation request was intercepted. No deliberate out-of-memory test was performed. Include output, full-band arrays, table pairs, workers, ray batches and save buffers in preflight. On the coated rocket a naive two-way split of 16 frequencies changed 43/48 complex entries, with eight VH discrepancies over 3 dB. The worst at 4 GHz, 60/0 VH shifted −82.93 → −58.75 dBsm, or +24.18 dB from a baseline 59.29 dB below peak. Preserving full-band subdivision and grouping gave exact agreement on that case. Width-one slicing on a separate rocket case differed by at most 5.69 × 10⁻¹⁴ dB. This is a memory improvement with a CPU cost. It preserves the current solver's grouping behavior, including the original frequency-dependence defect.

### A measured alternative for electrically smaller bodies

At fixed frequency the integral equation matrix is the same for every direction and incident polarization. Factoring once for all right-hand sides makes a dense solver competitive in some small problems. Exact fourfold rotational symmetry decouples signed edge orbits into four Fourier systems. The independent dense and symmetry-reduced solvers agreed within 1.34 × 10⁻¹⁵ m in the controlled timing tests. Their mean CPU times were 1.94 → 0.71 s for 912 unknowns and 20.52 → 6.36 s for 3,648 unknowns, about 2.73× and 3.23×. Symmetry requires the geometry, material boundary and discretization to map exactly. A single side pocket breaks it.

I then compared default GRIM PO and a **coarser full-wave calculation** on the same four-fin family, including setup and all 72 directions but excluding file I/O. Each row is the mean of two CPU measurements in ABBA order. The 1 GHz candidate used 912 unknowns against 8,208 in the reference. The 3 GHz candidate used 3,648 against 14,592.

| GHz | PO CPU s | Symmetric full-wave CPU s | PO misses | Coarser full-wave misses | Worst screened coarser error |
|---|---:|---:|---:|---:|---:|
| 1 | 3.80 | 0.55 | 92/144 | 0/144 | 1.83 dB |
| 3 | 4.43 | 5.18 | 60/136 | 0/136 | 1.60 dB |

The candidate and reference share the same electromagnetic formulation. These results measure internal convergence, with an independent Mie check on spheres. They are **not independent validation of a production replacement**. At 3 GHz the coarser solution differed from the finest by over 3 dB on three of all 144 co-polar rows, with a maximum 4.07 dB. All three had failed the reference screen. At 3 GHz, using an even coarser 936-unknown mesh for the two-wing case missed 44 of 128 screened rows. A fixed coarse setting is unsafe.

For removing the four offsets, the 3 GHz coarser calculation reproduced the sign of all 60 changes larger than 3 dB and the worst change error was 1.71 dB across 134 screened samples. For adding the recessed tail, it reproduced all 18 signs with a worst change error of 1.72 dB across 129 screened samples. These are promising targets for an independent second implementation or range check. See `core/headtohead.csv`, `sym_speed.csv` and `coarse_pairs.csv`. Dense storage grows quadratically and factorization roughly cubically in the number of unknowns. The largest 16,896-unknown case would take about 4.25 GiB for an unreduced complex matrix alone. There is no measured basis here for extrapolating that speed to the full example at 10 GHz.

## Recommended implementation order

1. **Make the same inputs repeatable.** Fix surface ownership, unit canonicalization, unique block identity, queued input verification, timing-array shape and collision-safe result publication. Add coordinate, rotation, triangle-order, planar subdivision, exact-zero impedance and frequency-group regression tests. Check complex phase after the analytic translation correction. Keep explicit mesh units and verify file identity on every handoff. These changes protect every run.
2. **Make model comparison a first-class PO workflow.** Save a study manifest of file digests, units, block mappings, solver revision, frequency and direction arrays, material samples and solve settings. Keep a common reference model. Compare the shared samples directly, show missing looks explicitly, and retain signed changes and peak depth. Repeat a model with another mesh. If that change can reverse the ranking or if independent field checks disagree with the sign, leave the comparison unresolved.
3. **Reduce cost without changing the answer.** Implement the tested fused phase calculation and bounded group replay with exact invalidation. Cache eligible round-body dispatches by full numerical input. Use cancellation-aware frequency slices with a process memory budget. Measure every change on smooth, fitted, coated and recessed shapes. Check complex VV, HH and VH, not just average power. Keep separate performance records for geometry changes, material-only changes and cache misses.
4. **Validate a second calculation path for short conducting vehicles.** Start with the full-wave calibration cases and multiple incident fields per factorization. Verify exact symmetry before reduction. Require a refinement check, condition or resonance monitoring and comparison to a separate solver or measured target. A combined-field formulation for closed conductors is worth testing for interior resonance robustness. Larger asymmetric models may need iterative or compressed operators. These are research options with no speed claims here.
5. **Address the remaining physical gaps with controlled cases.** Compare a plain body, then a single changed attachment, then combinations. Test currents and complex field increments at fin roots and wing joints. For each real opening, represent its interior and termination. Use independent cavity or aperture-mode benchmarks around cutoffs before relying on ray-only returns. Test coatings against measured angular reflection or a multilayer reference for the actual stack. A correction must survive held-out models and frequencies. A fit to the examples is inadequate evidence.

The practical decision criterion is per look. A change larger than 3 dB can still have the wrong sign. The current solver is useful for quickly locating sensitive cases and for the demonstrated smooth-body regime. Independent checks remain necessary before treating a fin, wing, inlet or exhaust comparison as settled.
