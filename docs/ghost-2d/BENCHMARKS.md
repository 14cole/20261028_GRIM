# Benchmarks and reproducibility

[Knowledge base](README.md) · [Experiment decisions](REJECTED_APPROACHES.md) · [Review sources](REVIEW_HISTORY.md)

The figures below come from named historical comparisons. Each row compares revisions or modes within its own study. Do not sum speedups across studies. CPU, threading, geometry, kernel path and timing boundaries differ. The same-mesh accuracy tests and the performance runs answer different questions.

## Stock airfoil sweep

**Question.** How much time did the assembly proposal save on the complete airfoil workload? The Linux test in [#63](https://github.com/14cole/20261028_GRIM/pull/63) compared parent [`1e208f4`](https://github.com/14cole/20261028_GRIM/tree/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5) with [`cbc136f0`](https://github.com/14cole/20261028_GRIM/commit/cbc136f06309194a1c2d9ae699460232b82f7b63). Both used four CPU cores. The candidate ran first.

| Measure | Parent | Candidate | Observed change |
| --- | ---: | ---: | ---: |
| Total wall time | 809.66 s | 771.75 s | 37.91 s less, 4.68% |
| Compressed assembly | 616.85 s | 579.41 s | 37.44 s less |
| Peak process RSS | 3,164.7 MiB | 3,164.1 MiB | 0.6 MiB less |

Another parent run took 792.68 s. Relative to that run the difference was 2.64%. All 7,220 complex field samples in the paired comparison matched byte for byte. Nearly all of the time difference was in assembly. The evidence supports a modest timing gain on this host and no dependable peak RAM saving. The separate 512-cutoff and reduced-workspace prototypes were absent. No matched 1–10 GHz result for the original `6a1e8a5` baseline is established by this pair.

### Reproduce the workload

Use the [stock exploratory runner](../../tools/GHOST/ghost_backend/run_local_monostatic_exploratory.py) and its [adjacent airfoil](../../tools/GHOST/ghost_backend/airfoil.geo). Paths resolve from the working directory. From a clean checkout root run

```sh
cd tools/GHOST/ghost_backend
python run_local_monostatic_exploratory.py
```

| Input | Required for this comparison |
| --- | --- |
| Surface and units | Unmodified `ghost_backend/airfoil.geo`, inches |
| Monostatic frequency | 1 through 10 GHz, step 1 GHz |
| Azimuth | 0° through 360° inclusive, step 1°. Retain the repeated physical direction at the endpoint. |
| Channels | VV and HH, 10 × 361 × 2 = 7,220 complex values |
| Mesh | One global P1 mesh per frequency, 20 panels per wavelength, grading off |
| Execution | Compressed CPU, angle batch size 256, standard experiment, projection off, four-core budget |

The script has no thread-count argument. Verify effective CPU allocation and solver thread settings separately. Each invocation creates a unique directory under `ghost_exploratory_results_20` with `requested_settings.json` and per-frequency exports. Retain the console output and check every frequency. The [exploratory profile](../../tools/GHOST/EXPLORATORY_RUNS.md) can export after a quality warning. It skips strict rejection, condition estimation and mesh certification. Compare complex amplitudes by frequency, angle and polarization. File timestamps and history text can differ.

## Comparison protocol

1. Pin the control and candidate SHAs. Use clean, isolated checkouts with identical inputs, Python packages and native library selection. Record geometry and material hashes, source units, final unknown counts, CPU, RAM, OS, BLAS, worker limits and relevant environment settings. Keep solver logs with each run.
2. Check each platform's native path. From the repository root run `python tools/GHOST/scripts/check_speed_paths.py`. On Windows follow the [DLL verification workflow](../../.github/workflows/ghost-2d-windows.yml) for the manifest hash, exports and actual load. Use native Windows Python for a Windows measurement. WSL exercises the Linux path.
3. Smoke-test each checkout, then time one fresh process at a time. Use at least two pairs in opposite orders, A–B then B–A, where resources permit. Keep background load and power settings comparable. Repeat when the difference is similar to run variation. For positive baseline time A and candidate time B, time saved is `100 × (A − B) / A` percent and speedup is `A / B`. Avoid reusing checkpoints across runs.
4. Capture process wall time including meshing and export for the airfoil sweep. Also record per-frequency and stage times. The asymmetric driver reports time around its solve. Record failed builds, fallback and replay time even when the final stage profile covers only success.
5. Report the peak metric and scope. Linux process peak RSS and Windows peak working set differ from a sampled process-tree peak. Split out retained operator and inverse bytes, forecast, scratch bytes, temporary workspace and observed peak where available. Record the actual backend per polarization, rank, coefficient counts and any shared targets. A paired query can be counted in both operator records.
6. Save the validation seed and coverage when reported. Use matched draws in a controlled harness to isolate a change, then vary them to look for rejections. Keep every timed run, including slow retries. Report paired deltas and spread. Compare against dense LU on smaller representative meshes separately.

## Accuracy checks

From `tools/GHOST`, run the regression suite in fresh processes with `GHOST_HMATRIX_PROJECTION_CHECK` set to `0` and `1`. The [Windows matrix](../../.github/workflows/ghost-2d-windows.yml) shows how the shipped library and both settings are tested. For representative cases run

```sh
python -m unittest discover -s tests -v
python scripts/benchmark_twod_asymmetric.py foil2 audit
python scripts/benchmark_twod_asymmetric.py blob3 audit
python scripts/benchmark_twod_asymmetric.py trap2 audit
python scripts/benchmark_twod_asymmetric.py bridge60 audit --experiment both
python scripts/benchmark_twod_asymmetric.py rotated80 audit --experiment weighted
python scripts/benchmark_twod_asymmetric.py sheet40 audit --degree 3 --sheet-pair disk
python scripts/benchmark_twod_asymmetric.py sheet192 audit --sheet-pair disk
python scripts/benchmark_twod_asymmetric.py slabs4 compressed --check-contact-rank
```

The [asymmetric driver](../../tools/GHOST/scripts/benchmark_twod_asymmetric.py) uses 72 directions from 0° through 355° in 5° steps, two polarizations, angle batches of 48 and one thread by default. It disables mirror LU. `foil2` applies camber and runs at **1.35 GHz**. It is a quick regression case. `trap2` distorts a magnetic dielectric, `rotated80` exercises a rotated 80 µm gap, and `sheet40` at P3 can expose a TM fallback. The slabs command checks rank only. Use `slabs4 audit --experiment contact` separately for fields and residuals.

**Check the actual partner storage.** In [A13](https://github.com/14cole/20261028_GRIM/blob/9ae8c428d8ba89523ad51ec9b8cbf94c66b312b5/audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/REVIEW.md), `sheet40` P3 requested disk but reported `sheet_pair=separate`, zero scratch bytes and a tiled TM fallback on all three trees. Use it to check recovery. Confirm `sheet_pair=disk` and nonzero `sheet_scratch_bytes` on `sheet192` for evidence of successful disk pairing. The reviewed #62 Windows log recorded 72,386,960 scratch bytes on that case.

**How to read an audit**

- The driver saves the compressed solutions, checks matching right-hand sides and evaluates `b − A x` against every row of the independently assembled dense matrix on the identical mesh. It reports the worst physical and equilibrated backward errors. Each must be at most **1e-12**.
- For each channel it computes `max(abs(F_test − F_dense)) / max(abs(F_dense))` over angles, with a tiny positive denominator floor. The limit is **1e-10**. Report absolute errors for zero or nearly zero reference channels. Check complex values before plotting decibels.
- The driver can print JSON and then exit unsuccessfully. Preserve both the report and exit status. Production acceptance against the retained operator and sampled rows can pass while this all-row audit fails. Record failures even when they reproduce on the control.
- Dense and compressed assembly share physics code. For a claim about physical accuracy, add an analytical series or independent volume solution where possible and refine the geometry and mesh. Separate faceting error, quadrature, discretization, compression and conditioning.

For timings use `compressed` or `dense` in separate processes. An `audit` holds additional dense data. At large sizes, first check memory admission. Use `blob34`, `blob47` or `kite34` with `compressed` for scale. Avoid assuming dense LU fits at 20,000–30,000 unknowns. Label comparisons between two compressed runs accordingly.

## Historical results

### General compressed solver

[Final #47 review](https://github.com/14cole/20261028_GRIM/blob/8239696026eec52313217a59525bea033f083c70/audits/claude-2026-12-12/ghost-2d-final-review-28bd5c9/REVIEW.md), `6a1e8a5` → `28bd5c9`. Linux x86-64, four-core host, approximately 15 GiB, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1. One thread, fresh processes, one solve at a time. Most large rows have only one run per version.

| Scene | Unknowns | Wall seconds, old → new | Peak MiB, old → new |
| --- | ---: | ---: | ---: |
| Kite PEC, 24 GHz | 15,322 | 217 → 171 | 1,692 → 1,628 |
| Asymmetric dielectric, 5.4 GHz | 19,436 | 177 → 137 | 1,971 → 1,717 |
| Kite PEC, 34 GHz | 21,514 | 491 → 379 | 2,869 → 2,727 |
| Asymmetric PEC, 34 GHz | 22,007 | 517 → 396 | 3,031 → 2,888 |
| Asymmetric PEC, 47 GHz | 30,277 | 1,100 → 948 | 5,347 → 4,873 |

The three largest cases differed by 1.1e-12 to 2.8e-12 in fields between compressed versions. At 30,277 unknowns maximum rank rose from 231 to 294 despite lower elapsed time and RAM. Rank alone is a poor performance verdict.

### Sheet and dielectric assembly

[Independent fusion study](https://github.com/14cole/20261028_GRIM/blob/173b0f79de337f44988302614271d3c2e6e2bd3c/audits/claude-2026-12-13/ghost-2d-pr49-pr51-review/REVIEW.md), `774366d4` → `f2b7b7c6`. One Linux thread, two curved bodies, a bowed card and a tapered free card. Dense memory and disk below describe dense residual storage. The later paired experiment is different.

| Unknowns | Backend | Wall seconds, old → new | Peak MiB, old → new |
| ---: | --- | ---: | ---: |
| 5,489 | Dense, memory | 73.5 → 30.7 | 1,083 → 1,072 |
| 10,923 | Dense, memory | 263.9 → 144.8 | 3,838 → 3,829 |
| 10,923 | Dense, disk | 258.5 → 145.8 | 2,024 → 2,026 |
| 10,923 | Compressed | 129.6 → 85.4 | 647 → 652 |
| 21,790 | Compressed | 368.7 → 250.8 | 1,497 → 1,519 |

Dense assembly at 10,923 unknowns fell from 154.7 to 44.1 s. LU then dominated. The two reviewed heads predate the final integration with the tie fix.

### Paired compressed assembly

[Updated #55 review](https://github.com/14cole/20261028_GRIM/blob/c782cf52857f5afc70819e435d20f857f52ae5f4/audits/claude-2026-12-13/ghost-2d-pr54-pr55-rereview/REVIEW.md), `5b0ced4b`, one Linux thread, median of two runs per mode. Each cell gives seconds / peak MiB.

| Unknowns | Separate | Paired in RAM | Paired on disk | Disk scratch |
| ---: | ---: | ---: | ---: | ---: |
| 14,997 | 154.5 / 1,029 | 111.1 / 1,505 | 113.4 / 1,041 | 477 MiB |
| 29,940 | 494.6 / 2,416 | 362.6 / 3,620 | 358.6 / 2,656 | 1,232 MiB |

At 29,940 unknowns disk pairing saved about 27% of elapsed time with about 10% higher peak RSS. Fields differed from separate compression by at most 2.0e-11 across the reported scaling cases. A different 30,212-unknown, four-thread [Linux study and Windows log inspection](https://github.com/14cole/20261028_GRIM/blob/8a0557f983443c5a7e1faead33e571bca3f4d199/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md) found a larger disk premium. In [Windows run 49187535778](https://github.com/14cole/20261028_GRIM/actions/runs/49187535778), separate took 323.26 s / 2,392 MiB and disk took 257.32 s / 2,896 MiB. One run per mode and separate runners for fault tests limit conclusions. The large reference was separate compression.

### Accuracy counterexamples

| Case | What to look for | Evidence |
| --- | --- | --- |
| Mixed sheet, relative permittivity 100 | At 48/96 panels per body edge/card, the field difference dropped from 5.61e-10 to 1.84e-12. At 64/128 it stayed 5.33e-11 and no correction ran. Record both counts. | [#54](https://github.com/14cole/20261028_GRIM/pull/54), [A9](https://github.com/14cole/20261028_GRIM/blob/c782cf52857f5afc70819e435d20f857f52ae5f4/audits/claude-2026-12-13/ghost-2d-pr54-pr55-rereview/REVIEW.md) |
| Rotated gap, standalone weighted | VV difference improved from 7.7e-11 to about 4.6e-12. A nested core at 1.7 GHz instead rose to 1.3e-10 despite small residuals. | [A10](https://github.com/14cole/20261028_GRIM/blob/8a0557f983443c5a7e1faead33e571bca3f4d199/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md) |
| Two dielectric bodies, `bodies600` | Standard equilibrated all-row error 1.538e-12, weighted 3.68e-14. The standard field difference still met the channel limit. | [A12](https://github.com/14cole/20261028_GRIM/blob/85af0c372bd71eb4a08ba5d300eec7c8d8cdd88a/audits/claude-2026-12-14/ghost-2d-pr60-rereview/REVIEW.md) |
| Distorted coating, P3 | Field error 9.46e-12 and physical backward error 1.15e-13 alongside equilibrated error 3.83e-12. See the review for the 1,866-unknown recipe. | [A12](https://github.com/14cole/20261028_GRIM/blob/85af0c372bd71eb4a08ba5d300eec7c8d8cdd88a/audits/claude-2026-12-14/ghost-2d-pr60-rereview/REVIEW.md) |

These measurements belong to the cited revisions. Sensitivity to seed, conditioning and platform makes exact last-digit agreement an unsuitable success criterion.

### Direct flux and tile checks

Independent Linux results from [A13](https://github.com/14cole/20261028_GRIM/blob/9ae8c428d8ba89523ad51ec9b8cbf94c66b312b5/audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/REVIEW.md) cover the two **draft** heads listed in the [review ledger](REVIEW_HISTORY.md#direct-flux-and-tile-integrity). Direct flux timings used four assembly workers and three validation seeds in alternating fresh processes. Peak memory is in MiB. The baseline for each arrow is the compressed solver with the flag off.

| Case | Compressed seconds, off → on | Peak MiB, off → on | Max operator rank, off → on | Dense LU seconds / MiB |
| --- | --- | --- | --- | --- |
| `apart520`, 8,320 unknowns | 171.9–178.4 → 27.2–27.9 | 4,459–4,570 → 541–554 | 250 → 35 | 22.8 / 2,281 |
| `probe17`, 8,704 unknowns | 29.7–30.4 → 30.1–31.2 | 585–615 → 555–616 | 36 → 36 | 23.9 / 2,486 |

The `apart520` median dropped from 173.9 to 27.7 s. The maximum inverse rank stayed at 54. VV and HH differences from dense LU were 2.46e-12 and 3.14e-12 with the flag enabled. On `probe17`, VV improved from 8.19e-11 to 3.31e-11 without a timing gain. Dense was faster than either compressed run on those two sizes. The 16,640-unknown direct solve took about 67 s without a matched dense reference.

For #62 the forced-tile, one-worker medians were 14.04 → 14.84 s on 2,896 unknowns and 89.51 → 92.22 s on 8,588. Peak RSS was essentially unchanged. The four-worker timing ranges overlapped. These costs apply to tile integrity, separate from the direct-flux comparison.
