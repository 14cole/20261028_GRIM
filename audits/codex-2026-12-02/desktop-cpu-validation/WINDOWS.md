# Windows desktop CPU budget validation

We ran six fresh 1–4 GHz airfoil sweeps through the desktop Solver tab. Each sweep computed 181 monostatic angles and both polarizations with Standard mesh certification, automatic backend selection and the shipped Windows x64 DLLs. The two experiments used separate Windows Server 2025 hosted runners. Each exposed two physical cores, four logical processors and about 16 GiB RAM. The process affinity mask included all four logical processors. Stock and candidate alternated within a runner. Counts below come from worker PIDs and grants, with actual CPU activity independently sampled about every 0.25 s. The harness observes decisions and uses the ordinary Run button.

| Experiment | Tree | Fresh sweep times | Peak process-tree RSS | Active frequency workers |
|---|---|---:|---:|---:|
| A/B/B/A | `3fef600` | 68.23, 67.91 s | 1.73, 1.72 GiB | 2 |
| A/B/B/A | `1b2a3b3` | 58.11, 57.34 s | 1.97, 1.99 GiB | 3 |
| Final confirmation | `3fef600` | 45.17 s | 1.72 GiB | 2 |
| Final confirmation | `63623b7` | 39.06 s | 2.03 GiB | 3 |

On the first machine, the mean sweep decreased from 68.07 to 57.73 seconds (15.2% less wall time). Three simultaneous one-CPU-grant workers were actively accumulating CPU time in 184 and 185 samples across 47.7 and 47.8 seconds of overlap. Summed tree CPU increased from 130–131 to 155–156 CPU-seconds and the peak RAM reservation increased from 4.25 to 5.87 GiB. Both stayed within the run's allowed CPU and memory grants.

The final candidate adds a faster search for a RAM-admissible pool width on larger machines. On this second machine the actual final candidate `63623b7` again reached three single-thread workers, accumulating CPU together on 121 samples with 31.4 seconds of three-worker overlap. The final pair finished in 45.17 seconds on stock and 39.06 seconds on the candidate (13.5% less wall time). We keep these separate from the earlier alternating run set.

Each export had 1,448 raw complex samples. Every candidate field was bit-identical to its same-host stock result. The ordered frequencies and angles, polynomial order, panel count, mesh certification, quality gate and chosen backend matched throughout. Every frequency reported native_horner table evaluation. No unit retried or fell back to the parent. The four focused production regression modules passed all 23 tests for 1b2a3b3 and all 26 for 63623b7. Sampled tree RSS counts shared pages in each process. Neither run measured interactive desktop responsiveness or UI latency on a physical workstation.

## Reproduce

The earlier sibling directory `../airfoil-frequency-concurrency` supplies the read-only GUI instrumentation. The exact checkouts, environment and commands are in `.github/workflows/windows-desktop-cpu-evidence.yml` and `.github/workflows/windows-desktop-cpu-final.yml`. To rescore the raw evidence from this directory:

```sh
python -m zipfile -e windows-desktop-cpu.zip abba
python score_windows.py abba/measured
python -m zipfile -e windows-desktop-cpu-final.zip final
python score_windows.py final/measured --pair
```

Both archives include the .grim exports, resource and worker event streams, native diagnostics, regression output and scored records. The archive scorers were replayed locally after the CI runs.

* `windows-desktop-cpu.zip`: 870,158 bytes, SHA-256 `c845d2c1a2cfce2b4d69f7f7cb4b0921047703144053c82310f92a3119aa11fa`.
* `windows-desktop-cpu-final.zip`: 433,766 bytes, SHA-256 `4f52753590330699c2a82e63ace874d8c6f83a06e0d6adbb8e6f6eb940b04746`.

[A/B/B/A Actions run](https://github.com/14cole/20261028_GRIM/actions/runs/46803079648) · [Final confirmation run](https://github.com/14cole/20261028_GRIM/actions/runs/46803504162)
