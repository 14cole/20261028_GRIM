# Research history and solver decisions

[Knowledge base](README.md) · [Review records](REVIEW_HISTORY.md) · [Measured results](BENCHMARKS.md)

This is a map of the changes through [`1e208f4`](https://github.com/14cole/20261028_GRIM/tree/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5). PR numbers identify the changes. The [review ledger](REVIEW_HISTORY.md) distinguishes the code examined by an independent reviewer from later fixes on the same PR.

## Compression and factorization

**[#47](https://github.com/14cole/20261028_GRIM/pull/47) established the large-problem baseline.** The CPU solver evaluates self, touching and close panels with dedicated quadrature. The separated-panel path can use the native vectorized kernels. The hierarchical path groups admissible interactions by row cluster, samples a dimensionless operator and recompresses the fitted lists with QR and SVD. Products use factors restored to physical units. See [the operator](../../tools/GHOST/ghost_backend/compressed/hmatrix.py) and [numerical methods](../../tools/GHOST/NUMERICAL_METHODS.md#hierarchical-2-d-operator).

- For supported systems the default hierarchical threshold is 1,024 unknowns. Smaller or excluded compressed systems use tiles. `GHOST_HMATRIX_MIN_UNKNOWNS=0` disables the hierarchy.
- For two clusters with a positive gap `d` between support-inflated boxes, the strict test accepts a smaller diameter `D <= d`. Extra pairs require **both** sizes at most 1,024, `D <= 2.25 d` and `d >= 3 h`, where `h` is the longest panel in the pair. The cap limits transient work on high-rank lists. The [failed uncapped trial](REJECTED_APPROACHES.md#large-interaction-lists) explains why.
- The [inverse tree](../../tools/GHOST/ghost_backend/linalg/hierarchical.py) uses the retained operator. Small sibling blocks can use pivoted QR. Larger blocks can require adaptive range sampling. Track operator rank and inverse rank separately. A low-rank forward approximation can still produce a costly inverse.
- The [hierarchical factor](../../tools/GHOST/ghost_backend/compressed/hmatrix_factor.py) refines solutions and checks physical and scaled errors. Inverse construction tolerance, operator approximation tolerance and solve acceptance are distinct. A tighter inverse alone cannot repair an inaccurate operator.

**[#50](https://github.com/14cole/20261028_GRIM/pull/50) made fallback and sample coverage visible.** An unexpected hierarchy rejection followed by a successful tile admission warns and records the reason. A planned tile path is routine. The optional tight coating fit starts at 1e-13 for eligible conductors surrounded by a non-incident material. Inspect cost and fields on the case in question.

**[#52](https://github.com/14cole/20261028_GRIM/pull/52) fixed coincident densities.** On an axis-aligned face, sorting on just one coordinate could put interior and exterior copies of hundreds of the same nodes into different children. The stable secondary-coordinate sort applies to a tie that straddles the median. Half sizes stay fixed. The 5,248-unknown two-rectangle case then solved without raising the rank cap. Maximum differences from dense LU were 3.03e-11 VV and 5.67e-12 HH relative to each channel peak.

**[#53](https://github.com/14cole/20261028_GRIM/pull/53) and [#56](https://github.com/14cole/20261028_GRIM/pull/56) address distinct remaining problems.** The optional contact rule checks for close neighbours extending along the cut and vetoes replacement cuts that would divide other extended contacts. It is orientation-sensitive. Weighting instead gives weak equations and sources more influence in far fits. Standalone `weighted` on eligible multi-interface systems samples co-located densities together, halves the cross-fit allowance and uses a 5% SVD tail allowance. `both` uses the contact ordering and original weighting policy. Test all four modes when diagnosis depends on that distinction.

## Geometry and material semantics

Use the [input guide](../../tools/GHOST/GEOMETRY_INPUT_CHEATSHEET.md) for complete geometry rules. The points below explain common sources of misleading comparisons.

| Question | Interpretation at the snapshot |
| --- | --- |
| Can an electric impedance card float in air or bridge two solids? | Yes. Under [#49](https://github.com/14cole/20261028_GRIM/pull/49), a TYPE 1 sheet can end freely or terminate at vertices on disjoint homogeneous TYPE 3 solids. Split each body edge at a contact and match coordinates exactly. See the [100 mm bridge](../../tools/GHOST/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo) in metres at 1 GHz. |
| What happens at a terminating endpoint? | The insulating junction has no extra line source. The TE magnetic jump vanishes there. The TM longitudinal current remains unconstrained. Each solid keeps its own interior potential even when material IDs match. |
| Can a sheet run inside a solid? | The mixed formulation requires air on both faces of the sheet. It excludes embedded or branching sheets, a sheet along an interface, cavities, thin dielectric sheet models and additional opaque, layered or TYPE 5 boundaries. |
| Why can a second material have no effect? | TYPE 3 always has air on its `NEG_MAT` side. [#58](https://github.com/14cole/20261028_GRIM/pull/58) warns about a positive second flag. Use zero for air. For two bulk dielectric media use [TYPE 5](../../tools/GHOST/ghost_backend/geometry/geometries/material_examples/type5_two_dielectrics.geo) with the correct winding and flags. A counterclockwise inner TYPE 3 contour can model an air void. Changing its second flag cannot create a core. |
| Does taper direction matter? | Yes. [Linear, cosine and exponential tapers](../../tools/GHOST/GEOMETRY_INPUT_CHEATSHEET.md#impedance-tapers) follow cumulative drawn arc length and restart at each segment. They are spatial and frequency independent. Reverse endpoint impedances when reversing the segment to preserve the physical taper. Check element-center sampling by refining along the sheet. |

**Sheet and PEC is a separate formulation.** [#48](https://github.com/14cole/20261028_GRIM/pull/48) aligned compressed P1 with dense combined potentials for disjoint sheets and consistently oriented closed PEC loops. Both far-field potentials and trace jumps matter near an interior resonance. The reported asymmetric case improved from 8.35e-5 to 6.36e-13 of channel peak while median time rose from 6.34 to 8.16 s. Open contours and higher orders have separate restrictions. See [mixed sheet and PEC systems](../../tools/GHOST/NUMERICAL_METHODS.md#mixed-sheet-and-pec-systems).

### Welded contacts and finite gaps

At a perpendicular contact on a flat face with positive real relative permittivity, the static exponent is `nu = (2/pi) atan(1/sqrt(eps_r))`. The TE error can decay as slowly as `h_min^(2 nu)`. Refining only the bulk leaves that error almost unchanged. Consecutive meshes can therefore agree while both fields remain inaccurate.

- **Welded contact.** The [junction screen](../../tools/GHOST/ghost_backend/twod/formulations/sheet_dielectric.py) uses permittivity magnitude and evaluates the flat and angular cases. Either exponent below 0.25 triggers the limit. The flat threshold corresponds to a magnitude above about 5.83. The minimum graded size has a 4 nm floor, so geometric rescaling need not preserve results when it binds.
- **Free end.** Preserve the air gap. At each frequency the solver checks the closest point on sensitive finite TYPE 3 panels. A flat exponent below 0.25 and a distance at or below one fiftieth of the free-space wavelength trigger the screen. Outside it, convergence still needs evidence.
- **Consequence.** Affected TE/VV and paired certification stop. Specified meshes report `junction_limited` and the affected frequency. TM-only certification follows its own tests. Refine both faces across a gap. For a weld, follow the [contact study](../../tools/GHOST/NUMERICAL_METHODS.md#checking-a-sheet-contact-in-te). Its three-level Aitken estimate is diagnostic only.

At 1 GHz the independent [gap study](https://github.com/14cole/20261028_GRIM/blob/173b0f79de337f44988302614271d3c2e6e2bd3c/audits/claude-2026-12-13/ghost-2d-pr49-pr51-review/REVIEW.md) reported TE errors around 5% for a 10 µm gap and 6.75% for a 1 µm gap with relative permittivity 40. The often-quoted 0.9% came from a lower-contrast example. These are geometry-specific field errors against a finite-element reference.

## Shared work and numerical correction

**[#51](https://github.com/14cole/20261028_GRIM/pull/51) reduced repeated quadrature.** Matching rules allow several layer operators to share one traversal. Unequal rules retain independent calls. Dense TE and TM can reuse the original body coefficient buffer, rescale interior derivative rows and replace sheet rows and columns. Both polarizations retain separate factorizations.

**[#54](https://github.com/14cole/20261028_GRIM/pull/54) added a mixed-sheet solve check.** Both compressed backends check the equilibrated 1-norm backward error on the retained operator. Above 1e-12 they attempt one correction of the incident batch and check again. Inspect `sheet_before`, `sheet_checked_error` and corrected column counts. This is linear solve refinement. It leaves the mesh and the junction screen unchanged.

**[#55](https://github.com/14cole/20261028_GRIM/pull/55) added optional paired assembly.** Compatible monostatic mixed sheet and dielectric solves may share queries. Disk mode streams TM block rows up to 16 MiB during assembly. Larger rows remain resident through validation. A rejected joint fit retries the polarizations independently. Scratch damage, write failure or refused reload can trigger a separate rebuild under live memory checks. Cancellation propagates. [#57](https://github.com/14cole/20261028_GRIM/pull/57) added [large Windows measurements](../../tools/GHOST/scripts/benchmark_twod_sheet_scale.py) covering normal and fault paths.

**[#59](https://github.com/14cole/20261028_GRIM/pull/59) preserved planner order.** After a finite hierarchical sheet correction misses the limit, Automatic prefers an untried, admitted dense solve. If that is unavailable or fails in a retryable way, one fresh tiled replay may follow. Explicit compression, cancellation and nonfinite residuals do not initiate this correction retry. A replay can repeat completed frequencies. Include those costs in elapsed time.

## Integrity and acceptance

**[#60](https://github.com/14cole/20261028_GRIM/pull/60) protects retained hierarchical data.** CRC32 covers near blocks, dense far lists, factor pairs and placement from construction. Layout checks also cover permutations and product indexes. Checks run before factorization, on upgrades and rebuilds, and at release. Streaming output is checked before each batch. An integrity failure in use escapes optional inverse fallback. Explicit compression stops. Automatic can discard the request and retry under admission limits.

| Check | What it can miss |
| --- | --- |
| Exact calibration and independent validation rows | A localized defect outside the probes. Record the seed, coverage and `max_sampled_relative_row_error`. |
| Optional far-list projection | An erroneous input to the fit, an unqueried coefficient or a cancelling perturbation. |
| Block and layout CRC32 | Damage before sealing, collisions and objects outside the protected arrays. The tiled backend at this snapshot lacks equivalent checks. |
| Same-mesh dense LU | An error shared by both assembly paths, a wrong material assignment or unresolved surface geometry. |

See [integrity experiments](REVIEW_HISTORY.md#operator-integrity) and [the outstanding tile proposal](ROADMAP.md#independent-proposals) for the evidence boundary.
