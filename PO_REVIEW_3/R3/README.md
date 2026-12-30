# R3 · Coupling a cyclic body to attached panels

**The corrected discrete modal solve agreed with the complete electric field solve within 0.5 dB on all 2,367 eligible samples, including 1,563 held out, while dropping even one mode failed the 95% goal on the two-panel fixture.**

This is a working prototype for a triangulated, cyclic bare body. The full vehicle need have no symmetry. Codex built the reference and prototype outside GRIM using [its earlier full-wave kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). GHOST does **not** solve the body in this test. The results establish a matrix identity and a way to implement it with actual seams on small closed conductors. They leave the smooth-body transfer to GHOST, zero-thickness junctions and full-size accuracy open.

## What changed at the junction

Each raised panel replaces part of a flat face with a translated patch and closed side walls. All triangles are on the exterior. The meshes have two oppositely oriented incident faces per edge. Volume and seam counts are checked. A Rao–Wilton–Glisson (RWG) current basis crosses each root edge. Even if the edge itself survives, that basis changes when just one incident triangle changes. The unchanged set requires **both** triangles, opposite vertices and signs to match.

| Fixture | Role | Sectors | Radius × length, mm | Raised panels in mm |
|---|---|---:|---:|---|
| Single | Development | 16 | 18 × 60 | Sector 0, strips 1–2, height 14 |
| Offset | Held out | 20 | 16 × 52 | Sector 3, strips 1–2, height 15, translated +6 in x |
| Pair | Held out | 12 | 20 × 68 | Sector 1, strip 0, height 17 and sector 8, strips 2–3, height 10 |

All are perfectly conducting, closed polygonal cylinders. Sectors start centered on +y and increase toward +z. Four equal axial strips start at the +x end with index 0. Each base triangle is split into n² triangles for n = 1, 2, 3, keeping the same physical shape. The same algorithm and mode tests apply to all three without fitting parameters.

| Fine mesh, n = 3 | Triangles | Final RWGs | Bare RWGs | Unchanged U | Removed L | Local P | Of P, seams |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single | 1,548 | 2,322 | 2,160 | 2,097 | 63 | 225 | 18 |
| Offset | 1,908 | 2,862 | 2,700 | 2,637 | 63 | 225 | 18 |
| Pair | 1,260 | 1,890 | 1,620 | 1,524 | 96 | 366 | 30 |

The [prototype](modal.py) assembles just the first block row of the bare electric field integral equation (EFIE) matrix Z₀, tracking the sign of the flux under rotation. It Fourier transforms the loads and diagonalizes that row, solves one 135 × 135 block per signed cyclic mode on the fine mesh and transforms the currents back. Let H be this action of Z₀⁻¹, partitioned between U and L. The final matrix has blocks [A, C] and [Cᵀ, D], where A is the old U,U block. Only the local rows [Cᵀ, D] are assembled on the changed mesh. For incident loads V, W on U, P the computation is

```
A⁻¹ = H_UU − H_UL (H_LL)⁻¹ H_LU
Y = A⁻¹ V                  T = A⁻¹ C
(D − Cᵀ T) J_P = W − Cᵀ Y
J_U = Y − T J_P
```

The first line enforces zero old current on removed supports. It uses solves with zero-extended V and C and unit loads on L. Reciprocity uses the ordinary transpose. The control labeled `restricted` substitutes H_UU for A⁻¹, retaining every mode. Its failures isolate the importance of this correction. The correction itself presumes nonsingular blocks.

This clarifies the [earlier interface finding](../../PO_REVIEW_2/R2/README.md). A plane-wave far-field return cannot supply the inverse applied to local loads, nor the fields tested against the new supports. A genuine GHOST coupling would require compatible near-field source and test maps, a junction basis and a separate convergence study in continuous azimuthal order. The cyclic orders here describe a discrete polygon with multiple unknowns per sector. Their number does not specify a GHOST cutoff.

## Reference and uncertainty

Azimuth runs from 0° through 355° in 5° steps from +x toward +y. Elevations are 0° and 25° above the waterline. VV and HH give 288 samples per fixture at each of 1, 3, 5 and 10 GHz. Levels are 10 log₁₀(4π|field in meters|²) in dBsm. Signed error is test minus fine direct EFIE. Depth is below the fine direct peak over the two polarizations, both elevations and all azimuths of that fixture and frequency.

[Direct reference](reference.py) solves the entire attached surface without symmetry reduction, using both EFIE and an equal-weight combined field integral equation (CFIE). A sample is eligible if the range of the four direct levels from n = 2 and 3 and both equations is at most 0.5 dB. This spread measures observed numerical disagreement. Shared geometry, quadrature and field evaluation can hide common errors. It is no bound on physical error, and there are no measurements here.

| Eligible out of 288 | 1 GHz | 3 GHz | 5 GHz | 10 GHz | All |
|---|---:|---:|---:|---:|---:|
| Single | 288 | 222 | 189 | 105 | 804 |
| Offset | 288 | 176 | 190 | 113 | 767 |
| Pair | 288 | 245 | 209 | 54 | 796 |

Of the 3,456 fine samples, 1,089 remain unresolved. In particular, only 54 of 288 qualify on Pair at 10 GHz. EFIE alone moves by more than 0.5 dB between n = 2 and 3 on 61, 38 and 108 samples respectively. Across **all three refinements** the complete cyclic calculation matches the corresponding direct EFIE in all 10,368 comparisons to a maximum 6.47 × 10⁻¹⁴ m in complex field and 2.08 × 10⁻¹⁰ dB in level. This close match is expected for two factorizations of one discrete problem.

## What the controls show

| Eligible samples | Auto PO misses >3 dB | Restricted misses >3 dB | All but last mode within 0.5 dB | Full within 0.5 dB | Gain within 3 dB vs PO |
|---|---:|---:|---:|---:|---:|
| Single | 317 | 61 | 799/804 | 804/804 | +317 |
| Offset | 129 | 69 | 762/767 | 767/767 | +129 |
| Pair | 348 | 83 | 588/796 | 796/796 | +348 |

All-mode correction recovered 794 eligible PO misses and lost zero. Across all fine samples, including unresolved ones, PO missed 1,387 and the all-mode calculation missed zero against the same-mesh direct EFIE. This comparison uses GRIM's public estimate on n = 2 with default settings, all four frequencies together and no coating or GHOST option. The surfaces are electrically small. GRIM itself [flags the size](po.csv). The gains describe these calibration controls only.

Dropping the unique Nyquist mode gave 119/288 within 0.5 dB on Pair at 1 GHz and four errors above 3 dB. The estimated 1-norm condition number of the local Schur complement rose from 9,433 to 71,516. Even a low incident frequency did not protect a localized seam load from truncation. Convergence was uneven. At Offset, increasing the highest signed order from 6 to 7 raised the eligible count of >3 dB errors from 12 to 51. The trials apply a spectral mask to the solved bare currents before local correction. They measure accuracy, with no timing claim for dropping modes. The largest estimated condition numbers at n = 3 with all modes were 25,575 for a bare modal block, 9,123 for H_LL and 25,147 for the Schur complement.

![Pass rates against the 95 percent goal by retained cyclic modes](convergence.png)

### Selected eligible looks

All use the fine meshes above. Units are dBsm for levels and dB for error, depth and reference span. Full matches the direct level to the decimals shown.

| Fixture | GHz | Az, el | Pol | Direct | Full | PO | Trial | Trial level | Trial error | Depth | Span |
|---|---:|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| Single | 5 | 150°, 25° | HH | −35.34 | −35.34 | −26.17 | Restricted | −58.86 | −23.52 | 15.66 | 0.43 |
| Offset | 5 | 310°, 25° | HH | −30.04 | −30.04 | −35.52 | Restricted | −41.47 | −11.43 | 9.37 | 0.45 |
| Pair | 1 | 180°, 0° | HH | −28.08 | −28.08 | −30.74 | 11 of 12 | −24.82 | +3.26 | 9.46 | 0.14 |

### Misses by depth

Each entry gives automatic PO errors over 3 dB divided by the number of samples in that band. The full calculation had zero such errors in every populated band. [Depth data](depth.csv) also cover all truncations and the restricted inverse. A dash means no eligible samples.

| Below peak, dB | VV all | VV eligible | HH all | HH eligible |
|---|---:|---:|---:|---:|
| 0 to <10 | 288/1,105 | 239/1,017 | 449/1,123 | 363/952 |
| 10 to <20 | 229/459 | 90/195 | 227/462 | 93/184 |
| 20 to <30 | 89/146 | 5/10 | 77/129 | 4/9 |
| 30 to <40 | 15/16 | — | 8/10 | — |
| 40 or more | 2/2 | — | 3/4 | — |

### Levels and signed differences by azimuth

| Fixture | 1 GHz | 3 GHz | 5 GHz | 10 GHz |
|---|---|---|---|---|
| Single | [1](single_1.png) | [3](single_3.png) | [5](single_5.png) | [10](single_10.png) |
| Offset | [1](offset_1.png) | [3](offset_3.png) | [5](offset_5.png) | [10](offset_10.png) |
| Pair | [1](pair_1.png) | [3](pair_3.png) | [5](pair_5.png) | [10](pair_10.png) |

![The effect of dropping one mode at 1 GHz on the two-panel fixture](pair_1.png)

## Cost and limits

| Fixture | Dense EFIE 3 GHz, s | Modal 3 GHz, s | Modal all four, s | Auto PO all four, s |
|---|---:|---:|---:|---:|
| Single | 4.35 | 1.34 | 6.09 | 7.14 |
| Offset | 6.88 | 1.59 | 7.09 | 15.43 |
| Pair | 2.91 | 1.97 | 6.63 | 12.26 |

These are single wall-clock runs on a shared Linux host with one BLAS thread. The 3 GHz columns include mesh construction, assembly, solve and field recovery at n = 3. They exclude compilation and file I/O. The PO column uses 688, 848 and 560 triangles respectively at n = 2 and includes input and output. It is a workload comparison. Peak process RSS was 187.4 MiB for the modal experiments, 217.8 MiB for the separate dense EFIE timing and 135.5 MiB for PO. Modal therefore used about 52 MiB more than PO. The combined two-equation reference run is separate. RSS is cumulative per process, so individual rows are not independent peaks.

These small cases fit well under 32 GB. Dense local coupling, stored right-hand sides and growth of the per-mode block under refinement limit extrapolation. Even the largest fixture here has only 2,862 unknowns. No full-size capacity is demonstrated. The failure of the restricted inverse concerns a proposed shortcut in this test. It provides no evidence of a GRIM implementation defect.

## Repeat

From the repository root with the GRIM Python environment active, use

```bash
bash PO_REVIEW_3/R3/repeat.sh
```

Tested with Linux, Git, g++, Python 3.12, NumPy, SciPy and Matplotlib. The script checks the GRIM backend and GHOST against c7edff98, fetches the pinned prior reference commit if absent and builds the C++ kernels in temporary folders. The only local adapter packs changed rows using the existing F4 integrals. To rescore and draw without compiling, run `python score.py && python plots.py` from this directory.

- [Per-look levels and errors](levels.csv), [summary by frequency and polarization](summary.csv), [gains, losses and increased errors](gains.csv) and [identity by refinement](identity.csv).
- [Direct complex fields](fields.csv), [modal fields](modal_fields.npz), [PO fields](po_fields.npz) and [separate dense timing fields](dense_timing_fields.npz). Modal keys are fixture, n, GHz and either `restricted` or `corrected_m` with m the maximum absolute signed order. Arrays use azimuth, elevation and polarization, with the frequency axis before polarization for PO.
- [Direct reference diagnostics](direct.csv), [mode counts, conditioning, time and memory](systems.csv), [dense EFIE timing](dense_timing.csv) and [PO timing](po.csv).
