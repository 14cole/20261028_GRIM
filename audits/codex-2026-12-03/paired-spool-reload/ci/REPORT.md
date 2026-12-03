# Native platform check of the spooled polarization reload

The production candidate was `cee12dacabe85c145a142050e3a20168aa7b3ef7`, against `b78da1fb830657bbc7eb55b3f19b343a4c6eec63`. The candidate's complete tree was `317b623c141b878bb357001ad373282a391ab05c`, with `863666cf4f3043120f861a726e180978fe0f8b6b` for `tools/GHOST`. All 93 tracked unittest methods passed with offscreen Qt on Windows Server 2025 x64 (14.612 s) and Ubuntu 24.04 x86_64 (5.996 s). Each platform loaded and hashed the packaged 2D near, far and table kernels and the BoR kernel. The recorded manifests give each library's basename and SHA-256. [Native validation run](https://github.com/14cole/20261028_GRIM/actions/runs/47052489334)

## Real Windows solve at the Linux refusal budget

Both revisions completed the 2,999-panel magnetic dielectric pentagon from Claude's study with a 1.125 GiB solve budget. This was a single-frequency P1 Compressed solve at 3 GHz, through `run_fresh`, with its documented `verified_cur` far method and 180 monostatic angles in both polarizations. The candidate and baseline ran serially in fresh processes on the same runner. A third process solved the identical mesh with Dense at 9 GiB for a field reference. The scripts observed the real reload and forwarded the original values to all checks. The project reported the requested Compressed backend and both quality gates passed.

| Windows measurement | Baseline | Candidate |
|---|---:|---:|
| HH bytes read from spool | 558,710,496 | 558,710,496 |
| Retained payload charged to the cap | 559,478,752 | 559,478,752 |
| Retained-storage allowance, bytes | 726,799,232 | 726,799,232 |
| Ledger checks for the 256 stored tiles | 257 | 257 |
| Peak working set, MiB (Windows high-water mark) | 833.1 | 817.7 |
| Complete elapsed time, s | 90.89 | 88.76 |
| Worst relative linear residual | 4.06e-10 | 4.06e-10 |

At reload, Windows reported that the allocator release was unsupported. The candidate called the helper once, taking 3.6 microseconds, and measured 116,621,312 resident bytes both before and after the call. The additional helper did not change either complex field: every one of the 180 TE and 180 TM samples was bit-identical across the two versions. Against fresh Windows Dense, the maximum difference normalized to each Dense channel's peak was 5.48e-15 TE and 6.98e-15 TM. Against Claude's archived Linux Dense run, it was 5.27e-15 TE and 7.36e-15 TM. Both revisions completed at the original budget, so no extra funded Compressed control was necessary. The one observation per revision does not establish a timing or RSS change. Dense finished in 33.95 s and used 1,332.7 MiB peak working set. [Windows artifacts](https://github.com/14cole/20261028_GRIM/actions/runs/47052489334/artifacts/15693892507)

## Small Linux job using the default far method

A geometrically identical pentagon with 192 panels, 384 unknowns, 180 monostatic angles and the shipping `full` far method naturally reached the tile-pair path with explicit Compressed and a 9 GiB budget. The experiment alternated baseline (A) and candidate (B) in the order ABBA BAAB on one separate runner. Each frequency was solved in its own new Python process under a two-CPU grant.

Every process loaded 2,359,296 bytes of partner payload and performed the initial and per-tile admissions. All fields matched bit-for-bit on both channels. The new allocator call measured 14.20–15.22 ms per job (median 14.51 ms). Median wall time from launching the interpreter through returning and writing the survey was 0.8915 s baseline and 0.8885 s candidate. Baseline ranged from 0.8714 to 1.1273 s; candidate ranged from 0.8847 to 0.8908 s. The first baseline was the slowest; the remaining baseline timings overlap the candidate's. The direct release has a measurable absolute cost on this small case. These four repeats per version did not resolve a change in complete-job wall time. [Linux artifacts](https://github.com/14cole/20261028_GRIM/actions/runs/47052489334/artifacts/15692404347)

## Reproduction and limits

In the Git evidence directory, `platform_run.py` launches fresh processes using `job.py` and the public data under `ref/`. Install the checked-out product's requirements and use two distinct, clean product checkouts. The operating system selects its original comparison. The result directory includes JSON for every job and complete complex fields for every publication. The Windows tight-budget and Dense references and the Linux default-path cost control are separate measurements. These are complete discrete-system solves on one mesh, without a mesh-refinement accuracy estimate. The Linux control measured the cost of the call on a small geometry; the large Linux refusal is studied elsewhere. A physical Windows desktop and macOS were outside this comparison.

```sh
python audits/codex-2026-12-03/tile-partner-native/platform_run.py /path/to/b78da1f /path/to/cee12da /path/to/output
```
