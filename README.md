# GHOST 2D on native Windows · QR, correction and recovery

[Engineering report](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/README.md) · [Handoff](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/HANDOFF.md) · [Numerical tables](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/NUMERICS.md) · [Timing tables](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/COST.md) · [Reproduction](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/REPRODUCE.md) · [Scheduling inventory](SCHEDULING.md)

**Recommendation.** Retain the exact-support QR and checked correction work for review. Hold automatic adoption until the operator-generation behavior, remaining operator errors and memory forecast gaps have been addressed. Keep weighted fitting experimental. This is an evidence-only branch. No product files, CI workflows or executable binaries are installed.

## What ran

The original Windows work began on December 18, 2026 and finished on December 20 before enrollment. Main-plan activity ran from December 19 at 23:05:59 to December 20 at 22:16:37 UTC. Independent reproductions and integrity checks followed. This publication preserves the sealed study, including its historical references to local-only status. The later [G2D-0002 observation and G2D-0005 coverage check](SCHEDULING.md) used existing data only. The native study had **zero matched pairs on PR #79**.

| Arm | Exact inputs |
|---|---|
| B | Unmodified [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| Q | B with the earlier [Phase 4 support QR](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/support-9031e3af.patch) enabled |
| R | B with only [01-qr-correction-recovery.patch](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/01-qr-correction-recovery.patch) from [97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12](https://github.com/14cole/20261028_GRIM/commit/97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12) |

The R patch SHA-256 is `adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c`. The [source record](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/pins.json) identifies the overlay and both comparison trees. [Host details](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/host.json) cover Windows 11, Ryzen 7 9800X3D, 31.1 GiB visible RAM and the numerical libraries. The clean study used one or four threads. The three native test suites passed 188, 193 and 204 tests respectively.

## Principal results

The physical and equilibrated limits were 1e−12 per column. The complex field limit was 1e−10 relative to the corresponding dense channel peak. Both polarizations and all 361 angles were included in the full grids. Audits used independent identical-mesh dense LU with angular compression off. A common mesh checks the discrete equations. It cannot certify continuum accuracy.

| Failing columns | B | Q | R |
|---|---:|---:|---:|
| coatLarge P1 standard, equilibrated out of 722 per budget | 722 | 722 | 722 |
| coatLarge P1 tight, same test | 202 | 0 | 0 |
| coatLarge P1 weighted, same test | 245 | 0 | 0 |
| Four admissible Linux cases tested on Windows, backward misses out of 2,888 per budget | 797 | 515 | 0 |
| Three larger forced tiles, equilibrated out of 2,166 at four threads | 306 | 306 | 0 |
| Phase 4 failure-selected full cases, any metric out of 45,486 | 19,757 | 18,353 | 18,353 |

- All 14 strict εᵣ 400 attempts were rejected, including dense controls. Of the 689,982 audited solutions and 129,698 reference columns in 318 systems, 17,328 and 2,888 were retained solely for diagnosis. They carry failed verdicts.
- All [136 previous groups](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/CATALOGUE.md) reproduced at full, shortest and active requests. Against B, R removed 1,465 failed columns and introduced 61 on the 63 distinct full settings. [Sensitivity checks](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/archive_additions.csv) upheld 58 of those 61. Q and R had identical masks there.
- **Operator change.** At width 27 on F005, R formed a tentative cross-generation proposal before the guard, then discarded it and retried all 27 angles. The first 27 returned HH angles remained on the old generation. No delivered column combined the old and new spans.
- **Field regression.** With the standard fit on the nested εᵣ 100 grid, VV field failures rose from 244 to 259 despite a lower peak. All 722 columns already failed equilibration. [Eight short reproduction jobs](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/REPRODUCE.md#two-short-reproductions) reproduce both findings. The second lab matched all 296 stored arrays and four compressed per-column tables.
- **Cost.** All 86,640 airfoil columns passed. Across 72 fresh band processes, R was 4.826–5.195% faster than B and 0.074–0.182% slower than Q in paired medians at fixed fit. No airfoil memory saving was demonstrated. R cost 5.28–10.11% more than B on the larger tiles. Tight P3 coatLarge retained 2,733 MiB against a 2,574 MiB estimate, reached 4,181 MiB median working set and still missed 361 columns.
- [Worker probes](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/timing/WORKERS.md) found the main process waiting on active tile workers. The earlier 9.85-second airfoil pause did not recur. The four-thread band timings also shifted during the trial. [All anomalous runs](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/results/timing/VARIATION.md) remain in the analysis.

## Verification without a solver run

From the branch root with Python 3.13, use the following commands. The second verifies the native coverage counts without opening private records. [Instructions for checking the hosted source](SCHEDULING.md#recompute-the-inventory) use the original Git object. Open [REVIEW.html](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/REVIEW.html) from an extracted copy for interactive plots.

```powershell
python -I -B ./benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/scripts/offline.py
python -I -B ./check_inventory.py
```

The [sealed folder](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/) contains 904 files. Its [manifest](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/SHA256SUMS.txt) covers all other files within that folder. The manifest SHA-256 is `575c83bc8a453ff717f534a2416856e5ab9b42829d5510d74ece32530d302b71`. The original local ZIP SHA-256 is `30036b628e3b29fa9829f8dbfd04755053bef3f56b685bca907acc206d732c8f`. Downloaded GitHub archives have different containers. Verify the extracted files against the supplied manifest.

[Methods](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/METHOD.md) · [Mechanisms and limitations](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/FINDINGS.md) · [Data dictionary](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/DATA.md) · [Research log](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/LOG.md) · [Raw record digests](benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/raw-sha256.csv.gz)

The raw index gives relative study keys, byte counts and SHA-256 for 69,185 private records. Their 164.24 GiB of numerical arrays, job files and logs remain at the origin. Raw vectors, local paths, credentials, generated solution directories and private machine identifiers are excluded from this publication. The portable study includes reproducible public or generated geometries, per-angle metrics, aggregate costs and failure records.
