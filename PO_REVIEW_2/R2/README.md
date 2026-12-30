# R2 · Can the complete round body replace F4's fixed block?

**The direct substitution fails even when the surface stays unchanged, and a local subtraction trial on axisymmetric controls leaves errors above 3 dB.**

This is a feasibility study at [c7edff98](https://github.com/14cole/20261028_GRIM/commit/c7edff98ee165cc1e925faa015015b7656e497e1). It checks two assumptions before building a mixed solver. There is no new coupled solver here. The tests establish no vehicle size or frequency that would meet the 0.5 dB target. The restricted inverse is a deliberately tested mathematical hypothesis. GRIM does not perform that substitution.

Repeat from the repository root on Linux with Python, NumPy, SciPy, Matplotlib, the GHOST runtime, Git and g++.

```sh
bash PO_REVIEW_2/R2/repeat.sh
```

The script retrieves [the prior Codex F4 source](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) by commit if absent and builds its libraries in a temporary directory. To regenerate the tables and figures from the retained data alone, run `python PO_REVIEW_2/R2/analyze.py`. Timings are single observations on a shared host with one worker per solve. The RSS column is the process high-water mark through that row. It cannot isolate incremental memory for a particular call.

## What changes at the root

F4 matches **both** triangles, the local opposite vertex and sign of each edge basis function. The original calibration bodies are faceted. In [supports.csv](supports.csv) at subdivision 4 the four-fin mesh loses 384 bare triangles and the two-wing mesh loses 320. The corresponding unchanged blocks have 10,880 and 10,992 unknowns out of 11,520 on the complete bare body. The new meshes have 128 and 96 edge functions respectively with one support on retained skin and the other on a new panel. Putting every old body function in the fixed block and only wholly new triangles in the second would mishandle those seams. An ideal sheet with zero thickness would have different attachment conditions.

For a discrete reciprocal electric-field integral equation let the full matrix be
`Z = [[A, C], [Cᵀ, D]]`. U labels unchanged supports and L the local ones. F4 needs the action of `A⁻¹` on the illumination and on C. For `H = Z⁻¹`, the restriction `H[U,U]` generally has the wrong action. If the required inverses exist, the correct finite-matrix identity is

```
A⁻¹ = H[U,U] − H[U,L] H[L,L]⁻¹ H[L,U].
```

[The PO wrapper](../../GRIM_Backend/po/calculation/round_body.py#L737) returns monostatic amplitudes. These do not give that local response. [GHOST's internal solver](../../tools/GHOST/ghost_backend/bor/solver.py#L3581) does assemble and solve modal systems, but the unknowns are meridian functions with pole constraints. The default closed-body combined equation differs from the reciprocal electric equation in F4. The [mode loop](../../tools/GHOST/ghost_backend/bor/solver.py#L2861) releases each factor and doubles positive-order contributions for its symmetric illumination and observation. A local load need not have that symmetry. A new implementation would need compatible tested operators and a junction representation, plus a convergence check for local drives. The identity above alone supplies none of those.

## A control with zero physical change

Codex used its independent RWG electric equation from F4 outside GRIM. The reference is a direct dense solve of the **same** discrete equations. The 120 mm long PEC cylinder has circumradius 20 mm and 16 sides. Subdividing 288 triangles into 1,152 preserves the entire boundary. Tag one or four adjacent sectors over the central 30 mm and reinsert the identical panels. The four-sector fine split assigns 24 crossing edges to the local block, leaving 1,620 unchanged and 108 local unknowns.

At 3 GHz, azimuth 115°, elevation 0°, HH, the fine direct solve gave −37.86283 dBsm, 21.33433 dB below peak. The restricted inverse gave −29.02664 dBsm, **+8.83619 dB**. Refinement moved the reference 0.01435 dB and the test 0.03149 dB. The corrected identity gave −37.86283 dBsm. In this split the estimated 1-norm conditions of Z, A and the correct Schur matrix were 887, 872 and 565. The full relative residual changed from 0.355 with the restriction to 3.5 × 10⁻¹⁵ with the correction.

| 3 GHz, four sectors, fine | Samples | Restricted misses >3 dB | Of those, 0–10 / 10–20 / 20–30 dB down | Restricted misses >0.5 dB | Corrected misses >0.5 dB |
|---|---:|---:|---:|---:|---:|
| VV | 37 | 4 | 0 / 4 / 0 | 35 | 0 |
| HH | 37 | 10 | 1 / 7 / 2 | 37 | 0 |

Of 70 reference-stable looks in these two rows, 12 missed 3 dB. Four still missed when both levels had to settle (29 retained). F4 and the corrected identity agreed with direct factorization within 1.6 × 10⁻¹³ dB in all 592 checks per method across both frequencies, meshes and tag widths. The reference is precise for testing this identity. Shared discretization and quadrature limit any physical inference.

With the full factor already available, this split cost 0.58 s for restriction and 0.89 s for the correction, recovering 14 looks within 3 dB. The added inverse columns and right-hand sides alone occupied 5.70 MiB for two arrays of 1,728 × 108 complex doubles. F4 using A directly took 0.81 s. Assembly and the direct solve took 2.97 s. Process peak was 332 MiB. These timings include diagnostic algebra.

[Diagnostic matrices](blocks.csv) · [Every level](block_levels.csv) · [Refinement](block_refinement.csv) · [All depths](block_counts.csv) · [Coarse 1 GHz](identity_1_1.png) · [Coarse 3 GHz](identity_1_3.png) · [Fine 1 GHz](identity_2_1.png)

![Fine identity control at 3 GHz](identity_2_3.png)

## How local is a difference between two fields?

Codex tested the cheaper subtraction separately. A square annular collar protrudes 6 mm from a radius 20 mm cylinder over the central 28 mm of its 120 mm length. A second profile has length 160 mm, radius 25 mm and an offset tapered collar 8 mm high. Both profiles and both cut fractions were specified before the runs. These are rotational controls. The second tests transfer without fitting. No fin approximation is inferred.

The numerical reference in this part **is GRIM's own GHOST** solving the whole collared cylinder. Codex built the comparison script outside GRIM. There is no independent physical reference for these two cases. The same GHOST combined-field solver evaluated all terms, so the comparison isolates the finite-piece approximation up to numerical errors shared by those solves.

```
Estimate = bare full cylinder + (collared piece − bare piece)
```

The shorter cylinders retain the central half or three quarters of the length, including the whole collar. Each cut is closed with planar caps. Each difference uses complex amplitudes in meters in the same coordinate frame. Subtraction removes the common response only to the extent that the collar interacts the same way with both sets of ends. A full-length piece would give the reference identically.

Both tests use +x along the cylinder, azimuth 0° to 180° in steps of 5° toward +y, elevation 0°, VV and HH. In this cut the GHOST meridional polarization is global H. Each profile segment has at least 14 elements per free-space wavelength and is then bisected to at least 28. Fine minus coarse in absolute dB is the refinement indicator, with a 0.5 dB cutoff. This is an observed change, not an uncertainty bound. A miss means absolute test minus reference strictly over the indicated threshold. Depth uses the maximum sampled reference for that shape, frequency and mesh across both polarizations. Crosses in the fine plots mark failed refinement for either curve. No levels are discarded from the raw counts.

**The longer piece helped at 3 dB overall but hurt at 0.5 dB.** In the common set where all four levels moved by at most 0.5 dB, the half-length and three-quarter estimates landed within 0.5 dB on 237 and 220 of 576 samples. They missed 3 dB on 68 and 56. Across all samples, keeping a longer piece raised the miss count for the stronger returns.

| Profile and polarization | Samples | Bare misses >3 dB | Half misses >3 dB | Three quarters misses >3 dB |
|---|---:|---:|---:|---:|
| Square VV | 148 | 73 | 14 | 20 |
| Square HH | 148 | 77 | 20 | 8 |
| Tapered VV | 148 | 87 | 17 | 14 |
| Tapered HH | 148 | 80 | 25 | 22 |

| Depth below peak | Half misses >3 dB | Three quarters misses >3 dB |
|---|---:|---:|
| 0–10 dB | 5/294 | 11/294 |
| 10–20 dB | 40/232 | 24/232 |
| 20–30 dB | 20/50 | 20/50 |
| 30–40 dB | 11/16 | 9/16 |

At 3 GHz, azimuth 30°, elevation 0°, HH, tapered collar, the reference was −22.52734 dBsm, 8.99199 dB below peak. The three-quarter piece gave −28.60623 dBsm (−6.07889 dB). The 68-element reference moved 0.07305 dB and the estimate moved 0.12965 dB. The estimate used 64 elements for the full bare cylinder and 58 and 54 elements for the collared and bare pieces.

At 10 GHz, azimuth 50°, elevation 0°, VV, square collar, the 168-element reference was −39.10691 dBsm, 26.98549 dB below peak. The three-quarter estimate was −57.70114 dBsm (−18.59424 dB). The levels moved 0.03169 and 0.11828 dB. The full bare, collared piece and bare piece had 156, 140 and 128 elements.

Compared with omitting the collar entirely, the half-length trial recovered 255 samples and lost 14 for a net gain of 241 within 3 dB. The three-quarter trial recovered 274 and lost 21 for a net gain of 253. Absolute error increased on 127 and 135 samples respectively. Of the 589 reference-stable looks, 74 and 62 missed 3 dB.

The eight fine whole-cylinder references took 39.55 s collectively. The fine bare runs took 26.90 s. Adding the two short solves at each setting cost another 60.72 s for half or 70.90 s for three quarters. These all-round controls gave the complete solver a time advantage. They cannot establish the cost of a mixed 3-D calculation. The 96-solve process peaked at 1,172 MiB. The three complex two-channel outputs per setting need just 3,552 bytes before overhead.

![Tapered collar at 3 GHz](taper_3.png)

| Profile | Level and signed difference by azimuth |
|---|---|
| Square | [1 GHz](square_1.png) · [3 GHz](square_3.png) · [5 GHz](square_5.png) · [10 GHz](square_10.png) |
| Tapered | [1 GHz](taper_1.png) · [3 GHz](taper_3.png) · [5 GHz](taper_5.png) · [10 GHz](taper_10.png) |

[Whole and cut complex fields](fields.csv) · [Per-look errors and refinement](collar_levels.csv) · [Misses by depth](collar_counts.csv) · [Depth totals](collar_totals.csv) · [Gains and losses](transitions.csv) · [Timing](costs.csv)

## Modes and memory

The fine whole-body square-collar runs at 1, 3, 5 and 10 GHz used 24, 52, 86 and 168 meridian elements. Their largest retained absolute orders were 5, 8, 10 and 14. The tapered cases used 28, 68, 106 and 208 elements and reached orders 6, 8, 11 and 15. Maximum estimated 1-norm condition numbers on these eight runs ranged from 177 to 2,509. All passed GHOST's internal modal tail check for their requested far fields.

A separate Parseval check illustrates the difference between a plane-wave stopping rule and local resolution. For the scalar indicator of one sixteenth of a circle, the coefficient magnitude at order m is `f |sinc(m f)|` with f = 1/16 and NumPy's normalized sinc. At orders −5 through 5, 39.3% of the squared norm is omitted. At −14 through 14, it is still 9.8%. This measures a prescribed discontinuous function only. It is neither a field error nor a required number of modes.

A complex-double square array alone consumes 16 N² bytes. At 32 and 64 decimal GB the absolute one-array ceilings are 44,721 and 63,245 unknowns. With two such arrays the ceilings are 31,622 and 44,721. Each omits the operating system, geometry, right-hand sides, modal factors, cross blocks and all other workspaces. A physical size limit would also need a tested refinement and mode criterion for the mixed formulation. No such criterion came out of these controls.

[Measured resources](resources.csv) · [Indicator check](mode_control.csv) · [Storage arithmetic](ceiling.csv)
