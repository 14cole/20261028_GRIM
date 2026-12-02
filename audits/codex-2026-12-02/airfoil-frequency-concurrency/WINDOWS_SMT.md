# Windows SMT and independent airfoil frequencies

Four independent frequency workers reduced mean whole-sweep time from **73.76 to 59.59 seconds (19.2%)** on one hosted Windows x64 VM with two physical cores and four usable logical processors. The larger pool used about 0.35 GiB more peak process-tree RSS. All four runs certified identical meshes and exported bit-identical complex fields.

## Experiment

The ordinary GUI Run button solved the repository's top-level `airfoil.geo` in inches at 1, 2, 3 and 4 GHz, at 181 monostatic azimuths from −90° through +90°, VV and HH. All runs used Standard certification and automatic backend selection on main `3fef600`. Each started a fresh Qt process with its own recovery directory. Windows Server 2025 reported a Xeon Platinum 8370C, two physical cores, four logical processors and 16 GiB installed RAM. The pinned packages ran on 64-bit Python 3.11.9. The shipping near, far and table DLLs loaded, near and far-tile paths were available and all 16 solved frequencies reported `native_horner` table evaluation.

In A the shipping parent scheduler calculated its usual two-slot budget. In B the research harness supplied the count of logical processors in the parent process's actual allowed affinity mask to the fresh automatic frequency-width calculation. Every frequency in both routes got one CPU grant. Both routes used the same four-worker ceiling, per-worker code, BLAS controls, recovery and RAM admission. The tests ran in A, B, B, A order on a single standard GitHub-hosted VM.

| Run | Distinct active solver PIDs at peak | Wall time (s) | Sampled process-tree CPU time (s) | Peak process-tree RSS (GiB) | Peak concurrent reservation (GiB) | Admission budget (GiB) |
|---|---:|---:|---:|---:|---:|---:|
| A1 | 2 | 74.05 | 143.52 | 1.723 | 4.25 | 11.55 |
| B1 | 4 | 59.61 | 188.16 | 2.077 | 7.34 | 11.88 |
| B2 | 4 | 59.58 | 188.63 | 2.074 | 7.34 | 11.94 |
| A2 | 2 | 73.47 | 141.48 | 1.725 | 4.25 | 12.00 |

The four worker calls overlapped for **34.41 and 34.22 seconds** in B1 and B2. In each run, 129 samples recorded all four workers simultaneously accumulating at least 0.05 CPU seconds in the preceding approximately 0.25 s. Every frequency took longer individually under SMT. For example, 4 GHz took 42.0–42.8 s with two jobs sharing the machine and 56.5 s with four. Overlapping all four reduced time to the last result at the cost of more CPU time, working memory and latency per frequency.

The scorer checked all 1,448 complex field values per export, requested axes/order, mesh certification, quality gates and CPU/RAM reservations. A separate replay read the archive’s four raw result files, counted PIDs directly from the event stream and recomputed RSS maxima from the samples. The four fields were bit-identical; the published per-frequency backend, polynomial degree and mesh matched in all cases.

## Decision and limits

This result supports a targeted test of SMT for independent small frequency jobs under memory headroom. Evidence for this choice covers one Windows VM, one geometry and four low-to-mid frequencies. The prior 1–10 GHz study used the physical-core budget on Windows. This experiment does not measure SMT at 5–10 GHz, under substantial memory pressure, on AMD CPUs or other operating systems, or within a single dense factorization. No production files changed.

The complete job ran in GitHub Actions run `46797479072`. The workflow in `.github/workflows/airfoil-windows-smt.yml` contains the exact preflight, pinned checkout and launch commands. To rescore the checked-in evidence, run the following from this report's directory into a fresh output folder.

```sh
python -m zipfile -e windows-smt-abba.zip replay
python bench/score_windows_smt.py replay/measured
```

`windows-smt-abba.zip` is 873,085 bytes, SHA-256 `2980e58e03b223275c128e5fa9865d15075d53218040b11de916c7ed8882b047`. It contains the four raw fields, recovery outputs, per-PID events, CPU/RSS samples, machine details, DLL hashes and the scored summary. A standalone copy of that summary is in `windows-smt-summary.json`.
