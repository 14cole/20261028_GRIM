# What a single missed row can do to a Compressed solution

**Retain an offline physical fault witness and a small gate regression.** Sampled-row rejection and recovery are meaningful product behaviors to test. An assertion that every one-row fault leaves the field within a target would already fail on this fixture. The normal shipping operator was accurate on the same mesh. This study introduces one controlled corruption in a research process and finds no spontaneous failure of the shipping builder.

## Controlled experiment

The withheld shape is an eight-sided asymmetric lossy magnetic dielectric in air at 7.1 GHz, 105 mm long, with relative permittivity 2.85−0.22i and permeability 1.24−0.08i. The public fixed-mesh monostatic solver produced both complex polarizations at all 180 directions, 0 through 358 degrees. Main is 394f782. P1 with 80 panels per side yielded 640 panels and 1,280 equations per polarization. The untouched hierarchical operator passed all its gates and agreed with a separate Dense solve on that identical P1 mesh to **2.18e−12 TE and 7.33e−13 TM**. The fixed solves apply the normal discrete quality checks. Some table comparisons use 1e−3 as an externally measured field criterion.

The plan selected a block by dimensions and rows by position before the first field result. The tested TE block was 320 by 320, rank 22. There were 64 exactly checked rows in the 1,280-row operator. The injected error multiplies **only one retained far-list row** by a scalar. Its direction follows the existing source pattern, so it is a coherent error. Sampling and operator coefficients outside the affected row/list are unchanged. The tests alter tree row 167 (unsampled) or the adjacent sampled position 168. Each fresh process has a single injection, performed before building operator norm estimates and validation. The 10 and 10,000 perturbations use a scaled Frobenius discrepancy of that multiple of the production list target, matching the units of Claude's random-direction experiment. Larger gain trials explicitly test whether the blind spot can ever affect the published field.

The ordinary solver checks backward error against its retained matrix and an additional set of exact equations. An independent observer also checks the **actual altered equation** against a fresh exact-oracle row and each of the 180 solved right-hand sides. It divides by the operator infinity norm times solution infinity norm plus right-hand-side infinity norm, taking the maximum over angles. This extra observer never participates in acceptance. The reported sampled backward error is GHOST's own metric, which takes the larger of physical and scaled norms on the exact samples. [Literal geometry](fault.geo) · [Plan](PLAN.md) · [Single-job runner](job.py)

| Unsampled TE intervention | Sampled matrix gate | Sampled solution backward error | Exact affected equation, backward error | Published TE change vs same-mesh Dense |
|---|---:|---:|---:|---:|
| None | 8.98e−13 | 4.59e−14 | 2.27e−16 | 2.18e−12 |
| 10 list tolerances | 8.98e−13 | 4.59e−14 | 7.94e−14 | 1.55e−11 |
| 10,000 list tolerances | 8.98e−13 | 4.59e−14 | 7.94e−11 | **1.53e−8** |
| Multiply row by 1.001 | 8.98e−13 | 4.59e−14 | 1.65e−8 | 3.18e−6 |
| Multiply row by 2 | 8.98e−13 | 4.58e−14 | **1.65e−5** | **3.18e−3** |
| Multiply row by 21 | 8.98e−13 | 3.18e−14 | **8.86e−5** | **6.27e−2** |

All six unsampled intervention jobs (including the additional 1e−7 relative-row-gain control) published through the H-matrix path. Their discrete quality gates passed, with the same reported overall maximum residual of 7.47e−15. The unmodified TM channel agreed with Dense to 7.33e−13. A doubled row is a deliberately large artificial fault, about 2.08e9 list tolerances on this fixture. At 10,000 tolerances the observed 1.53e−8 exceeds the study's 1e−8 comparison line. Its physical field remained within 1e−3. Claude's random-direction fault has a different response. The two amplitudes above compare like units across tests, without assuming that perturbation direction, geometry and conditioning are interchangeable.

Each of the six corresponding **sampled-row** jobs rejected the corrupted hierarchical operator and published via the checked tile Compressed fallback. The TE result agrees with same-mesh Dense to 1.67e−13. At 10 and 10,000 list tolerances the scaled gate measured 1.34e−10 and 1.34e−7 respectively, beyond its 1e−11 limit. The regression should require this fallback and a correct returned field when the sampled row is perturbed. The affected row in an arbitrary production job is generally unknown. This diagnostic measures the value of a deliberately targeted sentinel and does not establish a cheap universal detector.

## Physical reference

Two independently discretized native P3 meshes use 32 and 56 panels per primitive. Their 180-angle peak-normalized differences are 1.47e−5 TE and 1.16e−5 TM. The normal P1 Dense solution differs from the finer P3 by 3.26e−5 / 3.60e−5. The hidden doubled row produces a TE discrepancy of 3.17e−3 against the finer P3; the 21-fold row produces 6.27e−2. A conforming P4 volume finite-element calculation supplies a separate formulation, mesh generator, integration and far-field calculation. It uses complex outgoing cylindrical waves at an external matching surface. We reran this additional check after the sampled/unsampled effect was visible, at two volume densities, retaining every complex sample.

The fine volume reference uses 109,985 unknowns. Its change from the coarser volume mesh is 2.98e-06 / 2.88e-06 in TE/TM, and its discrepancy from fine boundary P3 is 1.04e-05 / 8.25e-06.

| Published solve | Max TE difference vs fine P4 | Max TM difference vs fine P4 |
|---|---:|---:|
| Clean Compressed | 4.259e-05 | 4.359e-05 |
| Unsampled, 10,000 list tolerances | 4.259e-05 | 4.359e-05 |
| Unsampled, doubled row | 0.003167 | 4.359e-05 |
| Unsampled, 21-fold row | 0.06272 | 4.359e-05 |
| Sampled, doubled row, tile recovery | 4.259e-05 | 4.359e-05 |

## Regression decision and reproduction

The source of the coverage limit is explicit in hmatrix._sample on main. It budgets at least 64 rows or one per geometric leaf when affordable, selects middle rows of the covered leaves, supplements with seeded rows when the minimum exceeds that count, and caps exact storage at 256 MiB per target. On very large systems that cap can reduce leaf coverage. A corrupt coefficient outside the measured rows can survive both this check and the exact-row backward checks if it changes the other equations' solution sufficiently little. This experiment covers the release's normal fixed-mesh Compressed path. No change in shipping defaults or tolerance is indicated.

The small synthetic regression builds actual HMatrixOperators for a known diagonal plus rank-one matrix using the production class, measures the true affected row independently, then verifies the sampled variant rejects the corrupted row. The held-out control allows a future stronger gate to reject it too. The physical regression in score.py checks both the complete release fallback and field output. Keep the small contract test for fast validation and the expensive cases with the research acceptance corpus; use the latter to challenge **candidate builders** in particular.

Set GRIM_ROOT to the GHOST main export at 394f782. Set PYTHON to the release numerical environment and FEM_PYTHON to a separate environment with volume_source/requirements-research.txt. The volume reference sources are copied from the previous Codex FEM study (also available in the 0348727 evidence archive). Use an otherwise free Linux CPU in BENCH_CPU. The experiments here used CPU 1 and one numerical thread. These are numerical validation runs; they include diagnostic exact-row queries and are unsuitable as timing benchmarks. Windows and a physical 32 GB desktop remain untested.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$PYTHON" regression.py
bash run.sh
bash reference.sh
"$PYTHON" score.py
```

[All metrics](summary.json) · [Raw-field scorer](score.py) · [Quick gate regression](regression.py)
