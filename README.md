# G2D-0043 · Reusing electromagnetic interactions across many illuminations

**Research decision** — Keep the current solver. Neither of these two prototypes warrants integration. Focus the next scale comparison on matrix assembly. In the 16-case screen the median share of standard elapsed time was **67.1% for hierarchical assembly** and **5.6% for factorization**. This is a component profile of forced compression on small problems. It cannot predict the speedup at automatic dispatch sizes.

[Case results](results.csv) · [Paired repeats](timed.csv) · [Aggregate and ranges](summary.json) · [Reproduce](REPRODUCE.md) · [Pinned program brief](https://github.com/14cole/20261028_GRIM/blob/3ba96e7d1d0c10b1f39a127ca170e6d73b035f96/orchestration/knowledge-base/ARCHITECTURES.md)

## Does the improvement survive a complete set of angles?

Three larger meshes, same stored operator and inverse per polarization, all 361 angles, both channels. Times below include prototype setup, angular compression, solves, residual work and reconstruction. They **exclude** original assembly, initial factorization, condition estimation, RHS formation, output projection and I/O. Seconds are medians over six order-balanced repeats per scene. Changes use the median of six within-round ratios. They differ slightly from ratios of marginal medians.

| Geometry | Unknowns | Main s | Nested s | Change | Block maps s | Change |
|---|---:|---:|---:|---:|---:|---:|
| Dielectric prism | 3,216 | 0.991 | 1.633 | +60.0% | 1.005 | +0.3% |
| Sheet and dielectric | 3,407 | 1.091 | 1.438 | +35.5% | 1.179 | +9.3% |
| Notched PEC | 3,509 | 0.918 | 1.545 | +67.5% | 0.923 | +0.3% |

Nested conversion lost all 18 comparisons. Block maps won 5 of 18, including zero of six on the bridge. The roughly 0.3% differences on the prism and PEC sit inside the measured spread. No evidence of a material time saving. For context the full instrumented main calls after subtracting the extra probes took about 9.35, 15.27 and 11.33 s respectively. They were each observed once. No full-request speed claim follows from these timings.

The key limitation was how much useful repeated work remained. On the larger bridge the preconditioner saw widths **33, 33, 7, 7** per channel after normal incident-field compression and correction. Multiplying a microbenchmark result by 361 would grossly overstate opportunity. Setup alone added about 64 ms for both channels there. See [bridge raw data](large/bridge.json) and [timing loop](timed.py).

## What was measured

[Unmodified main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) plus isolated Python research hooks in this evidence. [Panel generator](https://github.com/14cole/20261028_GRIM/blob/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio/shapes.py), with panel multipliers and frequency in the case records. Linux x86-64 Xeon Platinum 8573C cloud host, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Single assembly and BLAS thread, P1 global mesh, explicit hierarchical compression, ordinary fit and automatic angular reconstruction, mirror LU off. Dense references use direct RHS. Each invocation used a 5.5 GiB solver allowance. The external experimental arrays were additional research allocations.

The first 16 cases span 1,928–2,318 unknowns in eight families. Each includes the two polarizations and azimuths 0 through 360 inclusive, in batches of 256 and 105. Families cover PEC, impedance, sheets, dielectric and magnetic bodies, coatings including the airfoil, nested interfaces, separated or near bodies, and mixed sheet/body systems. The larger cases are remeshes of three of these geometries. All cases reached the intended paths. Operator coefficients and mesh digests matched across the compressed arms. Multiple arms share a process on each scene. The full-call order is fixed. Only the product and checked-solve comparisons below use repeated timings.

### 1. Shared nested bases

[Implementation](nested.py). Convert the existing low-rank row lists into a two-sided H² representation. QR of the opposite factor supplies weights for each normalized target list or source slice. Include ancestor samples restricted to each child and use bottom-up SVD with a relative Frobenius tail tolerance of 2e−14 for this additional conversion. Store leaf bases, interlevel transfers and small pair couplings. Apply with upward projection and downward expansion. Preserve the original dense near and dense far blocks. Keep the main inverse. This tests reuse on already constructed lists. Direct H² assembly, a nested direct factorization and an iterative FMM are separate possibilities.

The projected numeric operator payload increased **10.9% median** over 16 cases, or 11.6% without the airfoil. Only three decreased. Range −16.5% to +77.0%. The sheet/body bridge and loose configuration benefited, while some source bases needed many more directions than a single original list. The notched PEC had maximum list rank 21 and maximum source rank 133. Near blocks alone took about 51–92% of the original payload. The ratios include both polarizations summed. They count matrix entries including transfers and couplings and exclude indices, temporary work, and the original held control. They are not process RAM reductions.

### 2. Small block maps for the existing hierarchical inverse

[Implementation](reuse.py). Precompute the actions of the leaf and Woodbury correction LU blocks using double-complex GETRI on copies. Use matrix products for forward preconditioning, retaining original factors for other directions. Only eight panel members, one per family, plus the three remeshes were tested. Both approaches retain the normal solver checks. Product-only comparisons time the permutation-ordered root solve or the operator separately on fixed inputs. Sum the channel times per repeat, take the median paired time ratio per case, then the median across cases.

| Input width | Nested product vs original | Block map vs factor application |
|---:|---:|---:|
| 2 | +8.9% | −26.8% |
| 24 | +3.1% | −37.9% |
| 180 | −1.4% | −38.2% |
| 256 | −2.5% | −37.9% |

Two through 256 columns here are controlled product widths. They are not separate incident sweeps. Six repeats alternate which implementation runs first. The extra map arrays increased inverse storage by **33.5% median** on the eight panel cases (26.3–50.1%). The largest relative difference in a raw preconditioner application was 5.10e−9 on the airfoil. Retained refinement and checking mattered. Explicit block inverses should not replace the original stable path on this evidence.

## Numerical screens

Same-mesh direct dense LU, fresh physical matrix, all rows of every returned solution. Use main's [dense column metrics](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/dense.py#L364-L385) on b−Ax, with the original physical infinity-norm denominator and equilibrated metric from the dense factor's condition scaling. Field differences use the channel peak of the reference. Across all three larger cases every timed batch pair matched the solution hashes of the corresponding separately audited arm (108/108 polarization runs). All 13 local tests passed.

| Arm | Audited columns | Worst physical | Worst equilibrated | Worst field vs dense | Violations |
|---|---:|---:|---:|---:|---:|
| Main compressed | 13,718 | 5.82e−13 | 8.99e−13 | 1.05e−11 | 0 |
| Nested | 13,718 | 5.82e−13 | 8.99e−13 | 1.04e−11 | 0 |
| Maps | 7,942 | 3.06e−13 | 8.99e−13 | 9.85e−12 | 0 |

Preserved 1e−12 physical and equilibrated screens, 1e−10 field screen and 1e6 condition gate. Largest observed condition estimate 50,542. Worst nested product error on random forward, transpose and adjoint probes was 7.47e−15 relative, reaching 1.38e−12 on physical inputs. Worst changes in delivered fields relative to main were 2.17e−12 nested and 3.88e−15 maps. Across all arms magnitude and phase discrepancies versus dense stayed below 2.48e−9 dB and 7.36e−9 degrees. No reference samples weaker than −80 dB occurred.

## Scope and next steps

These checks isolate numerical change on the fixed discretizations. They do not establish continuous-boundary accuracy, physical convergence, reciprocity or energy conservation, high-contrast robustness, deep-null behavior, multi-thread scaling, capacity, or large-system crossover. No production changes. The new experimental arrays lack independent integrity and admission coverage. The original controls, transient expanded bases and audit copies remain in memory. Cumulative process peaks in the JSON cannot be compared by arm.

Prioritize assembling fewer coefficients or reducing cost per coefficient across the dense to compressed transition. Reopen nested storage if a construction method can avoid making the full old and new representations or a larger size shows a reason to expect crossover. Retain the [historical FMM comparison](https://github.com/14cole/20261028_GRIM/blob/3ba96e7d1d0c10b1f39a127ca170e6d73b035f96/orchestration/knowledge-base/ARCHITECTURES.md) for scarce-memory or few-illumination studies. No fresh FMM or GPU timing here. A manual inventory helper uses only an existing Windows Python and NVIDIA driver. The Windows desktop was untouched. No new installation or solver option required.
