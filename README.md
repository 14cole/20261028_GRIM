# GHOST 2D · G2D-0057 · Compression sensitivity and shared work

[Reproduction](REPRODUCE.md) · [33 fit comparisons](results/selection.csv) · [Dense audits](results/audit.csv) · [21 timed pairs](results/pairs.csv) · [Portable sheet audits](results/portable.csv)

This is an isolated Linux experiment on [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). No production implementation, approval, new user setting or change to precision, forecasts or numerical gates is proposed here.

| Candidate | Measured result | Decision |
|---|---|---|
| Earlier release of shared sheet buffers | 6.28% lower median paired peak RSS on 15,220 unknowns with matching fields | Strongest resource result. Await independent review and native Windows measurements. |
| More emphasis on small rows in nested materials | 226 field misses became zero out of 23,826 columns. Higher field discrepancies in 15 of 33 matched comparisons | Keep for investigation. Too little margin on the contrast-400 case. |
| Reuse reconstructed interaction magnitudes | Faster combined norm and condition work in 12 of 12 pairs. Coated case slower overall | Retain prototype for profiling. Broad runtime gain unproved. |

## 1 · Shared sheet assembly

The [standalone experiment](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/README.md) isolates the array lifetime changes in [0056](https://github.com/14cole/20261028_GRIM/blob/26237556b2afaa3a93b0e29215744b52ff7bbb63/README.md). It uses the shipped library, so the memory comparison is independent of the radial kernel prototype. Both timed arms share coefficient requests across the polarizations. The smaller workspace releases intermediate batch data earlier and defers endpoint copies.

| Round | Original shared peak MiB | Smaller workspace MiB |
|---|---:|---:|
| 1 | 1,097.4 | 1,014.7 |
| 2, reversed order | 1,087.4 | 1,019.1 |
| 3 | 1,095.9 | 1,027.7 |

All six large fields matched by digest. Rank, requests and retained operator bytes agreed. Median paired solver time changed by −0.63% with a range of −6.71% to +8.84%. The 12 small dense comparisons cover ramp, strips, fansmall and loose, including tapered and multiple sheets. Stock, shared and shared with reduced workspace all passed. Worst field difference from identical-mesh dense LU was 5.26e−12. The two shared versions also agreed on the solution and excitation hashes for every small batch. There was no large sheet dense reference. One large family cannot establish a general RAM saving. The independent Windows task is G2D-0058.

## 2 · Resolving the magnetic seed failure

The comparator **old** is [0056 cached](https://github.com/14cole/20261028_GRIM/blob/26237556b2afaa3a93b0e29215744b52ff7bbb63/cached.py). It already uses weighted compression, common sites for the two densities, a row power of 1.5 and a retained-system equilibration check. **pow** raises the effective row power to 2 while preserving the column power of 1. For original row scales r and existing adjusted scales a, the new fit uses r times (a/r) to the power 4/3. The underlying ratio cap of 8 before exponentiation gives a maximum multiplier of 64. The modification is limited to the weighted transmitting layout with multiple interfaces and an interface between two interior domains. It changes the fit, preserving the physical equations. See [trial57.py](trial57.py) and [the predicate](https://github.com/14cole/20261028_GRIM/blob/26237556b2afaa3a93b0e29215744b52ff7bbb63/scoped.py).

On the 3,522-unknown magnetic insert at 1.23 GHz the alternate draw indexed 2 exposed 123 field misses. These are offline comparisons to dense LU. Both backward errors passed. The following single-draw screen motivated the additional transfer tests.

| Change from old | Maximum field error | Max rank | Retained MiB | Shared requests, millions |
|---|---:|---:|---:|---:|
| Unchanged | 1.53e−10 | 61 | 168.9 | 7.80 |
| Half interpolation allowance, fixed absolute SVD allowance | 4.67e−11 | 94 | 226.3 | 9.81 |
| Quarter SVD allowance | 3.36e−11 | 111 | 213.8 | 9.09 |
| Raise column power to 1.5 | 5.66e−11 | 116 | 211.6 | 9.41 |
| Raise row power to 2 | 3.57e−11 | 60 | 169.8 | 7.66 |

Both polarizations improved on this draw. A direct-flux override left the result unchanged. Its kernel activation was not established. Tightening a truncation allowance can alter later rank guesses, so the interventions do not isolate one source of error. Three additional fits are in the scout rows of audit.csv.

### Transfer and limits

The screen includes 15 original geometries at draw 0, five more draws each of the magnetic and contrast-400 cases, two more on skew750 and two draws on each of [three new asymmetric shapes](unseen.py). This is **18 geometries and 33 unique matched geometry and draw pairs**. Draws are indexed streams from the pinned harness. The new shapes were frozen after selecting the method and before measuring them. They include offset and rotated inserts, non-convex outlines, dielectric loss and magnetic media. Other cases include concentric and eccentric interfaces, a three-layer stack and a P2 control. Each solve has 361 azimuths including the repeated endpoint and both VV and HH.

| Worst across 33 runs per arm | old | pow |
|---|---:|---:|
| All-row physical backward error | 9.32e−14 | 3.69e−14 |
| All-row equilibrated backward error | 5.44e−13 | 5.42e−13 |
| Peak-normalized complex field difference | 1.99e−10 | 9.69e−11 |
| Field misses | 226 | 0 |
| Magnitude difference | 6.50e−9 dB | 3.84e−9 dB |
| Phase difference | 6.24e−8° | 2.17e−8° |

All remaining misses in old came from draw 4 on the same magnetic case, 103 columns with peak error 1.99e−10 reduced to 7.13e−11. The revised result increased error on 15 of the 33 comparisons, up to 3.12 times the original. The contrast-400 cylinder at draw 1 went from 4.77e−11 to 9.69e−11, leaving only 3% margin. Median retained growth was 0.21%, maximum 9.53%. Request growth was 0.09% median and 8.65% maximum. Maximum rank grew by as much as 42%. Three four-worker checks also passed on the magnetic insert, stack and non-nested magnetic control. The magnetic draw 2 matched the single-worker field digest. The worker check used two CPU cores and is an accuracy control.

The additional [15,000-unknown VV](results/full-skew3750-TE.json) and [HH](results/full-skew3750-TM.json) tests used separate dense LU at 3 GHz on a rotated eccentric body. Both reference field digests matched the [prior measurements](results/previous.json). All 722 columns passed with worst physical and equilibrated errors of 8.76e−14 and 9.07e−15. Field error rose from 2.17e−11 to 4.26e−11 VV and from 1.21e−11 to 1.74e−11 HH. Maximum rank rose from 92 to 101, retained storage from 944.5 to 950.6 MiB and shared requests from 44.16 to 44.81 million. Counts include a shared request once. No speed comparison across studies is inferred.

### Physics checks

The [concentric series](results/series.json) is independent of compressed algebra. For relative permittivity 100 the worst P1 error fell from 3.36e−4 to about 8.45e−5 as the panels per boundary doubled from 384 to 768. For 400 at 768 panels the discrepancy from the analytical series reached 0.000580 dB and 0.00468°. On each mesh the maximum relative errors of dense and both fits agreed within 1e−10. The remaining physical discrepancy is far larger than the effect of these fit changes.

[Separate bistatic runs](phys57.py) used 24 incident and 360 observation angles on weak, stack, ecc and contrast100. Worst revised complex error vs dense was 8.16e−11. The maximum sampled reciprocity defect was about 2.01e−5, comparable to dense. The lossless power ratio stayed within 4.30e−7 of one. All lossy ratios were positive and below one. The 33-case panel reached only about −41 dB relative to channel peak. This cannot validate the proposed −80 dB phase range or rule out errors near narrow resonances.

## 3 · Avoiding a second reconstruction

[The prototype](norm57.py) starts with provisional row maxima from dense near blocks. During the normal norm pass it reuses each reconstructed magnitude to accumulate equilibrated column sums and maxima. It checks every provisional row scale against the final global maximum. A mismatch discards the provisional scaling and leaves the original equilibration path in place. Lazy storage, no positive low-rank block and insufficient retained storage also skip this route. The prototype reserves additional scratch and charges 16 bytes per unknown for retained scales where needed. The physical residual, condition estimator and thresholds are unchanged. This work does not extend the integrity coverage of cached scales.

[18 matched controls](results/scope.csv) covered conductors, impedance, sheets, mixed bodies, dielectrics, coated and magnetic media, a foil, gaps and higher-order bases. Each checked the norm and scaling arrays against the original traversal. Across runs the solution batches, excitations, condition estimates and fields matched exactly. All 36 dense audits passed with worst complex error 2.01e−11.

On four additional timed shapes the measured fields also matched the diagnostic runs. **One inherited failure matters.** On the 6,000-unknown rotated eccentric target, a fresh dense replay of all four versions gave the following results. See rows with reference replay in [audit.csv](results/audit.csv). The first two runs matched exactly on every excitation, solution, residual and returned field. Both guarded fits resolve this case without weakening acceptance.

| 6,000 unknowns | Equilibrated worst | Misses of 722 | Peak field error | Operator MiB |
|---|---:|---:|---:|---:|
| Standard main | 1.67e−12 | 546 | 2.27e−11 | 294.8 |
| Standard with fused traversal | 1.67e−12 | 546 | 2.27e−11 | 295.0 |
| 0056 guarded fit | 1.18e−14 | 0 | 1.41e−11 | 308.3 |
| Revised fit | 8.61e−15 | 0 | 1.55e−11 | 309.5 |

The three other timed shapes passed all checks. A passing product gate cannot certify every physical matrix row. The tighter guard on the retained operator also cannot detect every operator approximation error.

## 4 · Timing and checks

Each row gives the median of three **within-pair percentage changes** ordered AB, BA, AB. The check interval adds norm and condition time to account for work moving between stages. Solver time covers all stages and excludes interpreter launch. Peak is per-process Linux RSS. The [pair table](results/pairs.csv) preserves individual assembly, factorization, rank, query and storage observations. Stage counts for paired operators share coefficient queries.

| Change and case | Unknowns | Solver time | Norm + condition | Peak RSS |
|---|---:|---:|---:|---:|
| Fit, magnetic draw 2 | 3,522 | −0.14% | −3.03% | +0.13% |
| Fit, contrast 400 draw 2 | 3,072 | +3.56% | −2.18% | +0.31% |
| Norms, eccentric | 6,000 | −3.93% | −10.67% | +0.13% |
| Norms, strips | 1,589 | −6.05% | −21.21% | −0.17% |
| Norms, magnetic | 2,500 | −2.84% | −6.10% | +0.18% |
| Norms, coated | 2,408 | +1.55% | −15.74% | +0.25% |

The coated time increased in every pair. The magnetic fit ranged from −0.63% to +17.50%. These short tests on a shared Linux machine cannot resolve small differences reliably. Recheck the coated slowdown and condition-stage savings at larger sizes before considering integration. The sheet result concerns peak memory. None of these measurements supports universal scheduling, automatic fitting or a new user option.

### Validation record

* Linux x86-64, Intel Xeon Platinum 8573C, four logical CPUs of quota, 16 GiB memory limit, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1 and OpenBLAS. Timed jobs used one worker, usually pinned, with other isolated work on the host. Windows, macOS, GPU, multi-frequency scheduling and machine-wide commit were outside this study.
* Offline checks kept 1e−12 physical and equilibrated backward errors and 1e−10 channel-peak-normalized complex field error. Magnitude and phase use reference amplitudes at or above 1e−4 of channel peak. No new production criteria were introduced.
* [188 tests with norms](results/norm-suite.txt) and [188 with norms and nested fit](results/regression.txt) passed. The first version cached scales when every far rank was zero. One regression caught 1,536 extra bytes on a synthetic 96-unknown case. The corrected version bypasses that path. [Nine targeted tests](results/checks.txt) include far maxima, zero rows, rebuild, cancellation, allocation failure and refusal. [Nine sheet tests](results/sheet.txt) and [six portable checker tests](results/kit.txt) passed. These suites overlap.
* All norm benchmark arms had positive far rank. The first fit screen applied the extra exponent only to nested fixtures. An explicit predicate now restricts the operation to those layouts. [The first fit](initial.py) and [first traversal](prototype.py) are retained for traceability. The checksum inventory covers compact records, scripts and reports. A replication requires the pinned input trees and fresh numerical runs.
* Before any product decision, obtain independent and Windows measurements. Expand the high-contrast seed and mesh grid, especially around the contrast-400 near miss. Test deep nulls and larger asymmetric controls. Preserve the existing solver defaults and the independent architecture investigation.
