# What was changed and measured

[Findings](README.md) · [Reproduction](REPLAY.md) · [Review](REVIEW.md)

## Monostatic assembly

The discovery profiles found 0.50, 0.74 and 1.28 seconds in the local touching-panel integrator for asymmetric PEC, magnetic and high-contrast cases respectively. These were instrumented exploratory runs. Separate serial runs measure end-to-end performance.

The [candidate](touching.patch) affects the CPU routine for batched linear single- and double-layer integrals when two panels share a corner. This assembly is also used by other angular workflows. Each Duffy sample needs the separation vector between two points. The original implementation built an array with shape (pairs, nodes, 2) and reduced across its last dimension. The prototype forms the Cartesian components separately. It uses the same two products and sum to compute distance and the normal projection. Acute pairs still use the special derivative implementation. No discretization, quadrature order, kernel, cutoff, derivative convention, solver tolerance or RHS change is involved.

Each line basis has just two endpoint orderings. The candidate evaluates both node arrays once and gathers the one needed by each pair. The reversed case still computes the second subtraction to preserve roundoff. Batches of at most two pairs keep the direct basis construction. The shorter-lived temporaries reduce traced allocations. Retained matrices and factor workspaces can dominate the process high-water mark.

- [Component checks](src/corner.py) cover both choices of normal, reversed corners, batches of 1, 2, 5, 17 and 129 pairs, real and complex wavenumbers, direct and tabulated kernels, single and double layers together and separately. Lengths span five decades and test angles include 0.01°, 0.8°, 3° and 180°. Requested orders 6 and 11 both use the existing minimum of 20. Repeated test configurations reuse some geometry. The script checks every output byte. Tracemalloc peaks concern this specific call and exclude untracked native allocations.
- [Matched solves](src/mono_test.py) use 0 to 360 degrees inclusive in two batches of 256 and 105 angles, both VV and HH. One CPU process per arm. Both dense LU and hierarchical compression are compared against their corresponding baselines. For compressed solves a separate dense process checks every original column and all matrix rows. The heterogeneous material set includes lossy dielectric, magnetic, offset nested, a PEC-backed coating and conducting shapes. One- and four-thread assignments are fixed by [case](src/measure_mono.sh). The coated case is repeated with weighted fitting. Quadratic and cubic cases are regression controls.
- [Extra monostatic nulls](src/nulls.py) reuse the complete 426-angle controls on a PEC and a magnetic body. The pinned reference uses the same mesh and angles. New fields are compared byte-for-byte to the earlier unmodified implementation. For the circular dielectric control the analytical reference matches field and normal flux at radius 0.14 m using Bessel and outgoing Hankel functions with 40 orders. The polygon's difference from that series includes physical discretization error.

## Selective compression

The question was whether the small field discrepancy close to a zero could be reduced without paying the cost of tightening every list. The research fixture is an asymmetric dielectric shell with a displaced, wavy core. Its shell has relative permittivity 3.4−0.08i, and the main core has relative permittivity 100. This study uses the previous correction overlay and weighted hierarchical fitting with direct incident columns. Default production fitting is a different baseline. No data from a dense reference enter list selection.

An interface qualifies when both sides are material regions without incident fields and the larger material magnitude is at least eight times the smaller. The contrast of eight is an exploratory screen. It has no established universal physical significance. This prototype excludes systems with a conducting face for the selective arm. For VV (TE) the flux coefficient depends on permittivity. For HH (TM) the corresponding coefficient depends on permeability. Both trace spaces on a qualifying interface are marked in tree order. An entire list qualifies if its observation rows include a marked unknown. The unselected polarization retains its original fit. Overlap with a source column alone is insufficient.

The pinned compressor uses a tolerance for cross interpolation and a fraction of that tolerance for the final SVD truncation. Put multipliers f and g on the respective absolute allowances. The hook scales the fit tolerance by f and changes the tail fraction by g/f. This preserves the existing additional adjustment for paired sampling. The direct-SVD shortcut gets only g. Neither multiplier exceeds one. Fitting one list can change the pilot rank and therefore later sampling decisions, including for locally unmodified lists.

| Arm | Fit multiplier | Tail multiplier | Scope |
|---|---:|---:|---|
| base | 1 | 1 | Weighted with correction overlay 01 |
| half | 0.5 | 0.5 | Every list, both channels |
| sample, sample75 | 0.5 or 0.75 | 1 | All lists on qualifying dielectric systems |
| discard | 1 | 0.5 | Tail only |
| row, source, mixed | 0.5 | 0.5 | Marked rows, marked columns, or mixed rows, respectively |
| narrow | 0.5 | 1 | Lists with marked rows, both channels |
| te, interface in refine | 0.5 | 1 | Affected polarization and marked rows |
| coarse, leaf | 0.5 | 1 | TE lists above 256 rows, or at most 256 rows |
| pure, mixte | 0.5 | 1 | TE lists entirely on the core, or with only some core rows |
| interface in targeted | 0.5 | 0.5 | Affected polarization and marked rows |

The TE-only ablation on a purely dielectric contrast matches the interface test because permeability equals one throughout. The dual test exchanges permittivity and permeability for both materials and uses the identical angles. The stress controls shear and translate boundaries, shift the interior loop and change the core to 50−0.4i or 200−1.3i. The low-contrast control uses 11−0.27i. The [generator](src/transfer.py) operates on the prior pinned polygons. The 361-angle test in [angles](angles/) uses automatic angular compression on the same 736-panel grain case and an independent dense direct solve.

## Numerical criteria and limits

1. Compare each compressed density x against a fresh matrix A and original b. The full defect b−Ax is split into b−Hx on the retained operator H and (H−A)x. Each part uses the same dense-factor backward-error calculation. The maxima can occur at different rows. Do not add the reported maxima. The physical and equilibrated audit targets are each 10⁻¹² on every original RHS. A sampled or retained-system pass does not guarantee a dense audit pass.
2. Track maximum complex field error normalized by the dense peak **within each incident cut and polarization**. For monostatic scans use one peak per polarization. Keep the 10⁻¹⁰ comparison. Check the research targets 0.00001 dB in magnitude and 0.00001° in phase at amplitudes at least 10⁻⁴ of peak. Below that level, assess the complex difference against 10⁻⁴ sin(0.00001°) = 1.74532925 × 10⁻¹¹ of peak. Phase at an exact zero has no physical meaning. This proposal remains a study metric.
3. Near-null data are intentionally concentrated. Dense surveys locate reciprocal pairs of directions and add samples around two minima. The stored samples are actual solves and evaluations at those angles. Counts describe points near a small number of zeros, not independent events or an estimated failure rate. The null directions are found separately per mesh. A second test holds all directions fixed across three dense meshes.
4. Reciprocity checks use the square of incident directions and corresponding observations. Passive scattering is checked by the integrated-width to forward-extinction ratio on 360 uniformly spaced observations. The Fourier evaluation here is only for the extinction diagnostic. These checks do not substitute for a continuum solution or mesh convergence.
5. All runs use binary64 complex arithmetic. The harness requests the returned solution and records gate status for analysis. No production acceptance threshold, default, rank limit, memory reservation, mesh rule or hardware configuration changed. Synthetic changes of the cross-fit seed stress dependence on a normally fixed value. They are separate from the validation sample seed.

Timings are Linux measurements under a four-core CPU quota and 16 GiB memory limit, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1, using the pinned CPU libraries with mirror LU off. Timing processes ran one at a time, with no overlapping benchmark solves. Numerical surveys and profiling were allowed to overlap and their times should not be used for performance claims. Elapsed solve time includes condition estimation and the solver's own field work. Geometry construction outside the solve and reference audits are excluded. Small differences can reflect shared-host variation. No Windows, GPU, GUI, large-scale memory admission or new fallback results are claimed.
