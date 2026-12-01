# Two numerical ideas for first-run GHOST jobs

## Frequency-dependent Galerkin coefficients

A boundary-element entry contains a wave phase that can turn many times as frequency changes. For well-separated pairs, factoring out the known phase at the center-to-center distance leaves a slowly varying function. This idea is established for the 3D frequency-dependent boundary-element kernel. The test here uses actual 2D panel integrals and both the single layer S and the observer-normal derivative K. [Dirckx, Huybrechs and Meerbergen](https://doi.org/10.1137/20M1382957)

`phase_frequency.py` measures 64 independent straight far panel pairs per medium, up to 5.96 m center separation, both directions unconstrained, at 2–15 GHz. The panels satisfy electrical length at most 2.85 at 15 GHz. A local P1 panel pair contributes four entries to each operator. At 63 held-out frequencies, the metric is the largest relative Frobenius error of any 2-by-2 block, including weak derivative blocks. Sixteen-point Gauss per dimension matched the shipping Galerkin evaluator to 9.6e-15 on twelve comparisons. The table gives the worst result across air and a constant lossy dielectric.

| Exact training frequencies | Peak relative error after phase removal |
|---:|---:|
| 8 | 3.85e-5 |
| 12 | 8.18e-8 |
| 16 | 1.38e-10 |
| 24 | 4.72e-13 |

Direct interpolation of the complex coefficient at 24 anchors had worst relative error above 3 even in air. `dispersive_check.py` introduces a narrow passive material line at 10.37 GHz. The log-frequency fit then misses by 1.83% near the line with 24 anchors and 1.81% with 32, despite using the correct complex wavenumber in the phase at every frequency. GHOST accepts frequency tables of material properties, so a general sweep has to handle variation on the scale of those tables.

`wavenumber_check.py` uses the material wavenumber itself as the independent variable. It fits the phase-extracted coefficient on 24 real wavenumbers and evaluates the Chebyshev series at each requested complex wavenumber. The largest block error was 4.04e-13 on the Lorentz material and 4.68e-13 on its piecewise-linearly tabulated permittivity. Sixteen anchors reached 4.96e-10. This test covered weakly lossy media where the evaluated complex wavenumbers remain close to the sampled real interval. Strong loss, extrapolation and very weak signals require separate conditioning and overflow checks.

A job requesting 63 frequencies could trade 63 expensive far coefficient evaluations for 24 exact evaluations plus interpolation and phase reconstruction. Each requested frequency still needs a solve and an independent residual. Near, singular and thin-gap interactions should stay exact in an initial prototype. The benefit depends on shared geometry, the number of requested frequencies, and the fraction of wall time spent on the reused entries. Sparse sweeps, retries that change the mesh, and the extra unknowns from solving the low-frequency end on the finest mesh must all be charged. Twenty-four full complex128 matrices at 16,384 unknowns would require 96 GiB. Any credible prototype needs a compressed or tiled representation with a working-set budget, and should discard it after the current job. There is no measured GHOST wall or RSS improvement from these coefficient tests.

A next experiment would assemble the exact and frequency-dependent operators on the same mixed mesh, then compare end-to-end with ordinary Automatic at each frequency, including its smaller low-frequency meshes. Use both polarizations, 180 or 360 angles, lossy mixed interfaces and a resonant gap. Check all blocks on small jobs and exact independently sampled rows and all-angle fields on larger ones. Include bands crossing material-table knots. Hold a band and a geometry out when choosing a rule for fallback. Cap temporary memory before measuring complete sweep time, peak RSS and charges for failed gates.

## Complementary low rank for electrically long blocks

Butterfly algorithms divide the source and observer trees at complementary depths. A large oscillatory interaction with an expensive ordinary low-rank factor can have small-rank pieces across those complementary partitions. Butterfly preconditioners have been demonstrated for a 2D open PEC formulation and a compressed direct solver for large 3D PEC systems with multiple right-hand sides. These are plausible mechanisms for a large single-frequency, many-angle job. Their papers do not establish performance on 2D multi-region transmission or on this solver's meshes. [Liu and Yang](https://arxiv.org/abs/1901.11371) · [Guo, Liu, Hu and Michielssen](https://arxiv.org/abs/1610.00042) · [ButterflyPACK](https://scidac-fastmath.lbl.gov/software-catalog/software_butterflypack)

`butterfly_screen.py` assembles the actual nodal P1 single-layer Galerkin blocks between two curved polyline chains, each approximately 1.5 m long. At a relative Frobenius truncation tolerance of 1e-12 the 512-by-512 facing block has rank 23 at 2 GHz and 75 at 15 GHz. Its maximum complementary rank is 14 at 15 GHz. With one chain rotated by a quarter turn the corresponding whole ranks are 18 and 42 and the maximum complementary rank is 12. Increasing quadrature from six to eight points changes the 15 GHz matrices by at most 2.31e-14 relative. These calculations measure rank only. They omit K, dielectric coupling, near-field interactions, storage of butterfly transfers and construction or factorization cost.

`archived_rank_screen.py` checks the archived forward operator in Claude's exhaustive study. To identify lists worth investigating, it counts a list only if both dimensions are at least 256 and its stored rank is at least 48, or if it is dense at those dimensions. At 13,938 unknowns on mixed material only 10–11 of 246 lists qualify per polarization. Their entire payload accounts for 7.9–8.3% of measured near-plus-far forward bytes. On the 7,014-unknown mixed case the share is 1.8–3.1%. On the 12,874-unknown plain conductor it is 16.3%, and on the 4,416-unknown two-shell case it is 6.8–6.9%. These are the shares at one explicit screening threshold. They do not include inverse setup and do not bound the speed of an alternative solver. [Shipping operator inventory, commit d633b9e](https://github.com/14cole/20261028_GRIM/tree/d633b9e/audits/claude-2026-12-01/sparse-assembly/results)

At 32,768 and 65,536 unknowns, the archive tells a different story. I inspected the historical FMM scale validation, scale response, many-angle, Dense/Compressed, leaf-query and H-matrix integration records for those sizes. Their rank fields are aggregate statistics. The two retained JSON records in `archive_inputs` also specify enough geometry and accounting to obtain a lower bound. I reconstructed the exact dielectric star partitions without evaluating any coefficients, verified the tree and byte-counting code match the old revision, and matched both near coefficient counts and near bytes exactly. Both true partitions have minimum list dimension 256 and zero dense far lists. [65,536-unknown raw record](https://github.com/14cole/20261028_GRIM/blob/7a5e9fdabe0e22de1fd74ef01bb4a22f07567733/audits/claude-2026-11-14/fmm-scale-response-review/results/cap-only-65536.json) · [32,768-unknown raw record](https://github.com/14cole/20261028_GRIM/blob/7a5e9fdabe0e22de1fd74ef01bb4a22f07567733/audits/claude-2026-11-16/dense-compressed-review/results/b32768-180-compressed-none.json)

| Historical dielectric star | 32,768 unknowns, 180 RHS | 65,536 unknowns, 2 RHS |
|---|---:|---:|
| Far lists | 246 | 502 |
| Mean / max forward rank | 52.6 / 159 | 49.0 / 722 |
| Max inverse rank | 384 | 562 |
| Minimum retained factor bytes belonging to rank ≥48 lists | 836,316,014 | 3,384,282,135 |
| As a share of the entire forward operator | ≥41.7% | ≥52.5% |
| Assembly / complete wall time, historical seconds | 437 / 530 | 5,994 / 6,226 |

For a list with dimensions m by w and rank r, its factor payload is `16(m+w)r` bytes. Across all lists, call the measured factor bytes P and let W be the sum of `16(m+w)`. If every list were capped at 47, it could hold at most `47W`. If R is the largest observed rank, the payload in lists of rank at least 48 must be at least `max(0, P−47W)R/(R−47)`. The scripts remove index/offset metadata before calculating P. These bytes are candidates for study. They do not estimate achievable savings or give an individual list's rank. The historical solves exercised production operator routines on a synthetic, smooth fixed-mesh TE transmission fixture, with an experimental rank forecast cap in the 65k case. They did not run Automatic or model a complex mixed body.

I also queried an actual internal-node list from the 32,768-unknown star. `star_block.py` uses GHOST's `NativeOracle` dielectric system at air wavenumber 320 m⁻¹ with relative permittivity `3−0.08i`. It selects the maximum-area upper-level list by dimensions, breaking a tie by tree index, before reading any coefficients. The selected list has 4,096 rows and 12,288 columns across three source partners. A seeded stratified sample across the list preserves both trace unknowns at each selected node. The rank test uses shipping's dimensionless scaling, four bisections of the sample and a relative Frobenius-tail tolerance of 1e-12. Source and observer partitions have complementary depths.

| Submatrix | Exact coefficients queried per polarization | Whole coupled rank TE / TM | Largest complementary rank TE / TM | Exact query seconds TE / TM |
|---|---:|---:|---:|---:|
| 768 by 768 | 589,824 | 149 / 149 | 44 / 45 | 2.38 / 1.44 |
| 1,536 by 1,536 | 2,359,296 | 151 / 151 | 49 / 49 | 5.71 / 6.80 |

The larger diagnostic took 27.0 s total and 300 MiB peak including both channel queries and all SVDs. The individual exterior flux trace deserves a separate error check. Its isolated whole rank rose from 112 to 192 when sample size doubled, with complementary ranks up to 62 at the larger size. The coupled result weights trace families as shipping does, which can mask error in a weaker family. These are sampled submatrix SVDs, with two independent polarization queries per size and no measured solve speedup. The evidence archive includes the actual selected row/column indices, singular spectra and a 128-by-128 sample of original-unit coefficients per polarization. Elapsed times come from one shared Linux host and no comparison between polarizations is intended.

With these target shares, a bounded prototype on real production upper-level blocks is justified. Measure the full cost of constructing and applying complementary factors, independently compare all coefficients on the prototype block, and include a mixed geometry, both polarizations and numerous angles before investing in a solver implementation.

## Reproduction

Set `GHOST_TREE` to an export of the GHOST repository and `CLAUDE_RESULTS` to the sparse-assembly `results` directory at `d633b9e`. The scripts use NumPy and SciPy. Run from this directory with BLAS restricted to one thread for comparable kernel measurements.

```sh
export OPENBLAS_NUM_THREADS=1
python phase_frequency.py --ghost "$GHOST_TREE"
python dispersive_check.py
python wavenumber_check.py
python butterfly_screen.py
python large_rank_bound.py --root "$GHOST_TREE" archive_inputs/*.json
python star_block.py --root "$GHOST_TREE"
python star_block.py --root "$GHOST_TREE" --samples 1536 --out star_block_1536.json
python archived_rank_screen.py "$CLAUDE_RESULTS"
```

All constructed coordinates and validation frequencies are reproducible from the scripts. `phase_frequency.json`, `dispersion.json`, `wavenumber.json`, `butterfly.json`, `archive_ranks.json`, `large_rank_bound.json`, `star_block.json` and `star_block_1536.json` contain the measured errors, ranks and inventory. The tests ran on Linux. No complete GHOST solve, Windows benchmark or physical 32 GB desktop measurement is included in this note.
