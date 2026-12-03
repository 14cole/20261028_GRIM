# Fresh retained-tile worker sweeps on Windows and Linux

Product baseline `36cbcfe7c8429722e7329578eae655de9ba6d451`. Claude's public source and patches are at `b179bce88e5c62dcc87416a71153e74e3cdb9ccb` in `audits/claude-2026-12-03/issue27-retained-tile`. All jobs used the shipped native near, far and table libraries. Each pair of methods for a given shape and OS ran sequentially on the same hosted machine, with a new Python process per attempt. These are single timings except where the baseline control repeats.

All hosted machines reported two physical cores, four logical CPUs and roughly 15–16 GiB RAM. Linux used glibc 2.39. No macOS, musl or physical 32 GiB machine participated. The full-sweep Automatic CPU allocation was left as shipped. Every numerical comparison in the tables uses fixed P1 meshes with both polarizations.

On Linux, trim alone let both Compressed workers publish on the ring and the held-out spiral. With every retry charged, full-sweep time fell by 61.9% and 62.3%, respectively, against stock pooled Compressed. The patched pools finished sooner than sequential Compressed, although sequential Compressed produced the first field sooner on both geometries. Shipping Automatic chose Dense and finished sooner than all Compressed variants on both large films. On Windows the matched worker published on stock and its measured tile allowance stayed the same with trim.

## Linux ring

The magnetic film ring has 5,184 panels, 10,368 unknowns and a verified geometry SHA-256 of `856010849afe0ce11619515bc2706a57fc2c6e86bd9bfc8bf47a7cb13066b7cf`. The fresh desktop sweep used 3.0 and 3.06 GHz, 180 monostatic angles per frequency and channel, and a 9 GiB budget.

| Mode | Full wall, s | First publication, s | Tree RSS, GiB | Publisher at each frequency |
|---|---:|---:|---:|---|
| Stock Compressed pool | 637.17 | 426.13 | 4.244 | parent, parent |
| Trim alone | 242.98 | 242.09 | 4.307 | worker, worker |
| Decline alone | 570.81 | 360.38 | 4.244 | parent, parent |
| Both patches | 243.50 | 241.81 | 4.300 | worker, worker |
| Stock sequential Compressed | 412.33 | 206.19 | 2.134 | serial, serial |
| Stock sequential Automatic (Dense) | 118.85 | 60.49 | 3.589 | serial, serial |

Decline alone saved 10.4% on this sweep by recognizing the shortfall earlier. Both frequencies still required a second solve in the parent. The combined patch took 0.52 s longer than trim alone in this single run. The two trim variants differed from fresh serial Compressed by at most 3.02e-15 and from fresh Dense by at most 1.29e-14 of channel peak. All six attempts passed their discrete quality gates.

## Windows

The Windows worker published the ring field with the original 3.443264365 GiB booking before and after Claude's patch. Stock took 310.42 s and peaked at 2.11 GiB working set and 2.27 GiB private memory. Trim took 309.97 s, 2.09 GiB working set and 2.26 GiB private. Both passed the discrete-system gate. Every one of the 180 TE and 180 TM complex samples had zero numerical difference. Peak-normalized differences from Claude's archived 3 GHz Dense fields were 2.26e-14 TE and 1.31e-14 TM.

| At entry to TM admission | Stock | Claude trim |
|---|---:|---:|
| Current working set, MiB | 142.32 | 142.69 |
| Current private memory, MiB | 293.59 | 293.32 |
| Retained tile allowance, bytes | 2,998,478,208 | 2,998,478,208 |
| Unexplained live-residency charge, bytes | 0 | 0 |

Windows Server 2025 exposed two physical cores and four logical CPUs. The literal `witness.py` at `653e7ef` stopped on its explicit four-core condition for each product. We then recorded the native planner's real two-frequency allocation, one CPU and 3.443264365 GiB per worker. A separate instrumented replay generated the original four-core plan, verified its two-CPU grant against the archived data, and ran one real worker with both physical cores. The measured worker had no overlapping second solve. Its VV and HH solves both completed on the original booking on this host. We did not test four physical cores on Windows.

## Held-out Linux spiral

The 10,202-unknown two-turn film used 9.0 and 9.18 GHz, both polarizations, 180 angles each and a 9 GiB run budget. Stock initially launched two workers, which both deferred and left the parent to redo both frequencies. Adding trim alone let both workers publish and reduced total wall time by 62.3%. The combination changed that time by 2.9 s on this single run. Automatic chose Dense in the sequential reference and completed fastest.

| Mode | Full wall, s | First publication, s | Tree RSS, GiB | Publisher at each frequency |
|---|---:|---:|---:|---|
| Stock Compressed pool | 677.98 | 448.70 | 4.256 | parent, parent |
| Trim alone | 255.93 | 254.15 | 4.325 | worker, worker |
| Both patches | 258.85 | 256.52 | 4.262 | worker, worker |
| Stock sequential Compressed | 456.16 | 228.39 | 2.122 | serial, serial |
| Stock sequential Automatic (Dense) | 126.14 | 63.70 | 3.513 | serial, serial |

All five attempts passed their discrete field gates. Against fresh Dense, peak-normalized complex differences across both frequencies were at most 1.93e-14 TE and 1.54e-13 TM. Both successful pool variants differed from sequential Compressed by at most 1.36e-15. Claude observed exact numerical equality on his machine. Thread allocations differ between our one-CPU pool workers and our two-core serial solve; these experiments did not isolate the cause of the last-bit differences. The trim-only run extends Claude's spiral table, which tested the combination.

## Small pooled control

The S-shaped 1,500-panel film used 3,002 unknowns, 9.0 and 9.5 GHz, 180 monostatic angles per frequency and polarization, and a 3 GiB run budget. Both native pools reached two active workers and each worker published a frequency on every attempt. All patched complex fields equaled the respective host's first stock pool. Ratios to a fresh same-mesh serial Dense field were at most 1.52e-14 TE and 3.30e-15 TM.

| Fresh full-sweep wall time, seconds | Linux | Windows |
|---|---:|---:|
| Stock two workers, first run | 35.64 | 45.36 |
| Both patches | 34.75 | 43.60 |
| Trim only | 34.69 | 42.98 |
| Stock two workers, repeat | 34.39 | 42.57 |
| Serial Dense | 11.65 | 13.39 |

The Windows control uses the public sweep with a psutil process-tree sampler, Windows affinity query and a guarded multiprocessing entry point. Solver inputs and calls are the same as in Claude's script. Its 84 native suite tests also passed on the original combined patch. No release beyond these two experimental patches was tested in this workflow.

## Reproduction and interpretation

See `.github/workflows/issue27-linux-sweeps.yml` and `.github/workflows/issue27-windows-witness.yml` on this branch. The scripts verified product and study commits, applied Claude's literal patches in disposable copies, moved the archived results aside, and copied back just the three input geometries. The Linux jobs called `run_sweeps.sh ring`, `spiral` and `control2` unmodified, plus trim-only spiral and serial Dense control. Each used Claude's original `score.py` against its own fresh Dense result.

The separate checks require a published result and a passed discrete quality gate at both frequencies, and compare all 720 complex samples with fresh and archived references. Worker attribution uses `on_frequency_complete` from `execution/fresh_sweep.py`. When recovery is active, a spawned worker has already persisted and verified its result and the parent receives `None`. A parent retry supplies a result object. The timings charge both workers' attempts and parent retries. Tests address field agreement on fixed meshes; they supply no independent continuum reference.

`FRESH_SCALARS.json` includes the original `score.py` tables, first and full timing, memory, actual worker counts, per-frequency field errors, native-library hashes, and the Windows worker admission snapshots. The Windows arrays and the fresh Linux arrays existed only on the job machines. To regenerate the scalar archive:

```sh
gh run view 47027389308 --repo 14cole/20261028_GRIM --log > linux.log
gh run view 47028736400 --repo 14cole/20261028_GRIM --log > windows.log
python collect.py linux.log windows.log FRESH_SCALARS.json
```

- Linux complete sweeps https://github.com/14cole/20261028_GRIM/actions/runs/47027389308
- Windows ring and pooled control https://github.com/14cole/20261028_GRIM/actions/runs/47028736400
