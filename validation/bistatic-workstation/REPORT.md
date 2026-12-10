# Cloud validation of fixed-mesh bistatic Compressed

Product commit `3a246338e62650e802fd20676005e8c7ca0a8c6d` in PR #44. The verification branch has the same `tools/GHOST` tree (`e804028b9f4379111a4b62ba802899dafcf0a248`), including the distributed native libraries.

## Linux workload

A lossy, nonmagnetic dielectric quadrilateral used 8,192 specified P1 panels, giving 16,384 system unknowns per polarization. The request had two frequencies (12.25 and 11.75 GHz), 37 incident directions, 721 receiver directions and both polarizations. The driver deliberately requested directions out of order. It reopened the run from recovery, exported one file for each incident direction and verified all axes. For each frequency and polarization, we divided the largest complex amplitude difference over the full angular grid by the largest Dense amplitude on that grid. The threshold, fixed before the runs, was `1e-8`.

The cloud Linux environment had a 16 GiB cgroup limit, 17.59 GiB OS-visible RAM and four CPU slots. Dense used a grant of 11 GiB with one active frequency at a time. With two Compressed workers, each frequency needed a reservation of 1.25 times its forecast (2.861 and 2.806 GiB), plus 0.5 GiB per worker. Together this required 8.084 GiB. At the initial 7.85 GiB grant the scheduler chose sequential execution. We stopped that probe after 55 seconds and ran the complete Compressed sweep at 8.25 GiB, where both workers started. An outside process sampled the solver and its child processes every 50 ms. The recorded sum of process RSS can include shared pages more than once. Wall times include startup, recovery and final export.

| Backend | Simultaneous frequencies | Elapsed | Peak process-tree RSS | Software grant | Minimum available memory on host |
|---|---:|---:|---:|---:|---:|
| Dense | 1 | 675.2 s | 8.43 GiB | 11 GiB | 6.63 GiB |
| Compressed | 2 | 316.0 s | 2.73 GiB | 8.25 GiB | 12.46 GiB |

Both Compressed workers published their own frequency with the hierarchical factor for both polarizations. No worker failed or deferred a frequency. Each run peaked during solving or recovery. Final export peaked at 0.45 GiB for Dense and 0.22 GiB for Compressed. Every polarization passed the ordinary algebraic quality gate. The largest reported Compressed residual was 9.29e-16.

All 106,708 signed complex fields agreed across the 74 reopened final files. As a second check we read each file’s stored complex array directly using NumPy and matched the coordinate labels. Maximum errors are reported below as fractions of the corresponding Dense peak.

| Frequency | VV (TE) | HH (TM) |
|---|---:|---:|
| 11.75 GHz | 6.30e-13 | 3.28e-13 |
| 12.25 GHz | 7.78e-13 | 3.19e-13 |

On this workload the two-worker Compressed configuration completed in 53% less wall time and used 68% less peak RAM than sequential Dense. This single timing pair includes changes in the backend and the frequency schedule. Brief smoke tests shared the host during the first Dense frequency. The earlier 6,144-unknown case ran faster with Dense (91 s versus 136 s). The faster configuration depended on the workload.

## Cross-platform coverage

The same driver ran a smaller case with 256 panels, 512 unknowns, two frequencies, three incident directions and 17 receivers on GitHub-hosted Windows Server 2025 and Ubuntu 24.04. Both jobs passed their quality, export, memory and field checks. Across 204 complex samples per system the worst difference from Dense was 2.14e-14 of peak on Ubuntu and 1.25e-14 on Windows. These runs used the distributed libraries and ordinary application dependencies. [Hosted verification](https://github.com/14cole/20261028_GRIM/actions/runs/48457660305)

Separate GUI tests on both platforms exercised P2, switching between a specified and checked mesh, exporting, recovery and a hierarchical back end. All 142 applicable Linux regression tests passed in the earlier product review. [GUI tests](https://github.com/14cole/20261028_GRIM/actions/runs/48454715801) · [Earlier verification report](https://github.com/14cole/20261028_GRIM/blob/39689029b7c36b11e76221d93f136dbf915813af/research/bistatic-compressed/release-review/REPORT.md)

## Reproduction

From this verification branch, use the Python environment that runs GHOST. This command requests the Linux study's mesh, angular grids, CPU allocation and software grants. The runner respects the smaller limit when the host grants fewer resources.

```text
python validation/bistatic-workstation/workstation.py --panels 8192 --cpus 4 --workers 2 --incidences 37 --receivers 721 --dense-grant-gib 11 --compressed-grant-gib 8.25
```

To verify the archived fields directly, run `python validation/bistatic-workstation/evidence/check_archived_fields.py`. The [evidence directory](evidence/) also includes the full complex arrays, exported-file hashes, timing and RSS traces, both recovered manifests and the worker records.

For a quick installation check, pass `--smoke`. With no arguments the driver sizes the Dense reference to the detected memory budget. Use `--plan-only` to inspect that proposed mesh and both forecasts before solving. The output directory contains `summary.json`, timing and memory measurements, the geometry and all final exports. Each final export embeds the recovery manifest and input records. A successful verified export cleans up the temporary recovery directory.

Performance under physical memory pressure on a 32 GB desktop remains unmeasured. Agreement with Dense measures the error introduced by the backend on the specified mesh. The mesh itself was uncertified.
