# Reproducing the recovery validation

Repository `14cole/20261028_GRIM`. Production head `1f64447df3246497b1f5747174db188a50bbd279`. The earlier recovery candidate `5726e79` has no preallocation check. Baseline `5d39208da8635c4390de291b92991aed0ff39937`. The branch contains no new native code. The tests use the platform libraries shipped with the product.

## Product regression suite

From the chosen product checkout, with the project dependencies installed, run on Linux:

    export QT_QPA_PLATFORM=offscreen
    export PYTHONPATH="$PWD/tools/GHOST"
    python -m unittest discover -s tools/GHOST/tests -v

The equivalent Windows PowerShell setup uses `$env:QT_QPA_PLATFORM='offscreen'` and `$env:PYTHONPATH=(Resolve-Path tools/GHOST).Path`. Native Windows full-field evidence, including toolchain versions and applicable working-set/private-memory definitions, is archived at `500be2b` under `audits/codex-2026-12-04/dense-reprice-windows/`.

## Independent scoring and replay

Extract `EVIDENCE.zip`. Verify the archive hash from `ARCHIVE.json` and member hashes from `FILE_MANIFEST.json`. The subdirectories contain the following independent experiments:

- `review` holds the pinned inputs to `python rescore.py`, including Claude's prior results. This compares byte representations of finite, same-shaped complex arrays.
- `pent-peak` holds the 5.59 GiB Linux pentagon plan, exact literal geometry, references, externally sampled time series, stage boundaries and analysis scripts. Set the product checkout and output paths in the archived runner to local paths before executing. Its external sampler is deliberately separate from the process whose memory is being measured.
- `memory` contains the four Linux grant comparisons, additional tight-memory cases, and scripts to join externally sampled peaks to the phases. Follow its study workflow and pinned source refs. Independent frequency runs use fresh processes; host-to-host timings have different CPUs.
- `windows` includes the original successful and failed case records, working-set and private-commit measurements, DLL identities, raw complex fields and the scoring workflow.
- `controls` holds the two quality/condition refusal comparisons. Full study on branch `codex/ghost-dense-reprice-controls-2026-12-04` at `7b649f3`.
- `public-entry` holds the two-frequency public-runner and worker-booking probes. The numerical stalls are injected in these boundary tests; the Linux and Windows field jobs use the real stall.
- `variation` and `cubic` hold the repeated hierarchical tests. Full hosted study at `59f5e42`, `audits/codex-2026-12-04/cubic-regroup-replays/REPORT.md`. The report includes a non-mutating full-job trace command for future use on the host where the earlier regrouped solve published once.

Whole-process RAM is sampled from outside the solver and matched to monotonic-time stage records. On Linux the kernel high-water mark is also retained. Forecasts, samples and private committed memory measure different quantities. Timings include failed attempts; a refusal has no field-to-reference error.

The final Windows release suite, 5.25 GiB raw fields, guard decisions, checksums and exact repro scripts are on `codex/research-dense-first-matrix-windows-2026-12-04` at `c06b47e`, `audits/codex-2026-12-04/dense-reprice-windows/matrix-admission/WINDOWS.md`. The corresponding exact Linux release report is at `8d4bc8a`, `audits/codex-2026-12-04/dense-margin/RELEASE.md`.
