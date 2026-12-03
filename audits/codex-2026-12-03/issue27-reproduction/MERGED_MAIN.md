# Issue 27 on merged main

PR 28 merged the reviewed product commit `2540a9eaf023eae65d836095adf3f17640255e56` into main at `46ad4c9319bce4d3089b911233b7faac5629aef7`. Their complete Git trees match (`698edf0cc24e9d971ed4b5d070e5f45fa00f9b96`). The change returns unused heap pages to a supported Linux allocator before measuring resident memory for Compressed tile storage. It retains the existing booking, ledger and per-tile storage checks.

## Original public witness

The unmodified witness at `653e7ef` reported **published** on `46ad4c9`. The two-frequency plan booked 2 CPUs and 3.443264365 GiB for each frequency under the 9 GiB solve budget. The witness replays the 3.0 GHz worker. It completed 180 VV and 180 HH angles, passed the discrete quality gate and exited successfully. Witness wall time was 411.25 s. An independent process-tree sample measured a peak of 2.103 GiB. The published peak amplitudes in both channels matched the candidate witness.

The exact CLI output and sampler readings are in `results/merged-main/observed.json` and `results/merged-main/process.json`. The CLI validates finite fields on the complete angular grid. The earlier complete two-frequency run on the identical tree, including all 720 comparisons to serial Dense, is under `results/sweep-release-ring/`.

~~~sh
python audits/codex-2026-12-03/retained-tile-worker/witness.py --repo "$PWD" --product 46ad4c9319bce4d3089b911233b7faac5629aef7
~~~

The script path above is available on the witness branch at `653e7ef`. The section “Original public witness” in `REPRODUCE.md` shows how to export that script when running from a checkout of main.

## Independent checks on Claude's product review

I inspected the recovery records, the saved .grim files and the angle arrays in `audits/claude-2026-12-03/issue27-product-review/` at `1f9a8af`. On all three sweeps both workers saved a complete frequency. Across six files, all 2,160 complex samples agreed bit for bit with the matching earlier patched runs. Each frequency used the same fixed P1 mesh as its Dense reference. Each polarization's error below is the maximum over both frequencies of the largest absolute angle difference divided by that frequency and polarization's reference peak.

| Claude's run | Complete wall time | Peak tree RSS | Max TE versus Dense | Max TM versus Dense |
|---|---:|---:|---:|---:|
| Ring, 3.0 and 3.06 GHz | 309.1 s | 4.34 GiB | 3.60e-15 | 1.28e-14 |
| Spiral, 9.0 and 9.18 GHz | 280.8 s | 4.25 GiB | 1.91e-14 | 1.54e-13 |
| Small S-film control, 9.0 and 9.5 GHz | 41.7 s | 0.75 GiB | 1.49e-14 | 3.09e-15 |

The ring errors quoted as worst in the handoff (2.0e-15 TE and 7.3e-15 TM) refer to 3.0 GHz. The larger values in the table are at 3.06 GHz. Both results agree at roundoff scale.

I also reran the 68-sheet operator test. GHOST assembled 64 tiles in 14,352,640 bytes under the 16,777,216-byte cap. The withdrawn early-decline patch refused the same operator based on a 17,229,670-byte sampled lower estimate. This test covers operator construction. It supplies no claim about the subsequent inverse fitting within that cap.

## Platform coverage

The post-merge Linux checkout passed both tile-release regression tests. Full GHOST discovery passed all 86 tests on Linux and Windows on the tree that was merged. Those native test logs are at `c14d38e` under `audits/codex-2026-12-03/tile-heap-native-validation/results/`. The numerical Windows stock/patch comparison and the Linux two-frequency publication and field comparisons are in `REPORT.md` beside this note. The post-merge witness used a Linux container with a four-CPU allocation. A physical 32 GB desktop and macOS were outside that test.
