# Independent frequency-worker memory deferral and recovery check

Candidate `6d1b4e87609bd2c40b3fa4f56027002f77ba0b86` reports the frequency and original error when a spawned worker is unable to finish and its parent successfully retries. We reproduced that behavior on Windows Server 2025 and Ubuntu 24.04. The control case kept the usual Solve report. Baseline `46ad4c9319bce4d3089b911233b7faac5629aef7` recovered the same fields and omitted the cause of the retry.

The witness uses the real two-process spawn pool, actual planning, numerical solver, completion callbacks, recovery store, per-frequency GRIM exporter and Solve report formatter. The input has 48 fixed linear PEC panels and 18 incident directions per polarization at 2.45 and 2.15 GHz. For the fault case, a shim in the 2.45 GHz child raises `MemoryError("validation: injected worker RAM deferral 85b3, frequency 2.45 GHz")` at numerical dispatch. The control uses the same wrapper with injection disabled. The aggregate checks reopen the completed recovery directory, render its Solve report, then write a joined GRIM file using the same streamed exporter as the GUI. Each of the four sweeps per OS runs in a fresh interpreter. The individual worker observation files record two distinct child PIDs for each run.

| Result, on each OS | Original with fault | Candidate with fault | Candidate clean |
|---|---|---|---|
| Published by worker | 2.15 GHz | 2.15 GHz | Both frequencies |
| Retried and published by parent | 2.45 GHz | 2.45 GHz | None |
| Memory deferral counter | Absent | 1, including frequency, type and original message | 0, empty list |
| Scratch deferrals / lost workers | 0 / 0 | 0 / 0 | 0 / 0 |
| Dedicated notice in the Solve report | Absent | Present once | Absent |
| Relative complex-field difference from original clean run | 0 | 0 | 0 |

Every callback saw a verified completed frequency file. Each recovery run ended in the completed state with two individually readable GRIM exports. Loading the recovery directory returned the exact live-run fields in requested order on both hosts. Reopening that directory reconstructs the fields from frequency records. The completed candidate run also returned the original 2.45 GHz, `MemoryError`, and exact message when reopened. Reading the new aggregate GRIM archive preserved the same diagnostic in its metadata and rendered report. The two exported complex frequency planes matched the original single-frequency GRIM files exactly; the export sorts frequencies ascending. The ordinary clean folder and export displayed no notice. Baseline recovered the same fields but displayed no cause for the retry after reopening or exporting.

The complete candidate suite passed on each OS with no skips: 90 tests in 8.386 s on Linux and 15.058 s on Windows. Both used offscreen Qt and loaded the packaged 2D near, far, table and BoR libraries. Per-platform native hashes and complete verbose transcripts are in the results. This test uses fault injection to exercise reporting. The allocator fix and the rate of naturally occurring deferrals are separate questions. [Test run](https://github.com/14cole/20261028_GRIM/actions/runs/47039613345)

The first candidate `91680f4` displayed the live diagnostic but lost it on reopening the folder. It was tested on both platforms before the persistence fix. Original transcripts and evidence remain available. [Initial live-only run](https://github.com/14cole/20261028_GRIM/actions/runs/47038731569)

## Reproduction

Provide checkout directories for the baseline and candidate, two CPU cores, and an empty output directory. Install the shipped Python requirements before running. The harness leaves recovery directories, observation JSON, complete GUI report text and machine-readable fields at the supplied output path. The GitHub artifacts preserve the traces, angular fields, streamed aggregate GRIM files, and reports rendered from live, reopened and exported metadata.

```sh
python audits/codex-2026-12-03/worker-memory-telemetry/run.py /path/to/46ad4c9 /path/to/6d1b4e8 /tmp/telemetry-check
```

[Linux results](results/ghost-full-suite-ubuntu-24.04-6d1b4e8) · [Windows results](results/ghost-full-suite-windows-2025-6d1b4e8)
