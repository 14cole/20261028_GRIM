# GHOST 2D · Research evidence, 20 December 2026

[Forecast and controls](forecast/README.md) · [Compression and HH accuracy](compression/README.md) · [Reproduction](compression/REPLAY.md) · [Inventory](SHA256SUMS.txt)

| Study | Decision |
|---|---|
| G2D-0011 | Test 200 KiB per completed hierarchical multi-region frequency pair independently. Retain 192 KiB for the other hierarchical cases in this experiment. Reject a uniform increase. |
| G2D-0012 | The expensive meshes suffer from biased calibration samples. Recover equation coverage and tighten the experimental fit. Performance gains depend on mesh and the field margin is small. Hold promotion. |

Research only. No production changes, merges, new options or threshold changes. [Independent precursor](https://github.com/14cole/20261028_GRIM/tree/89117aabd2e957b0a8d5efd07529690b57977ee7/audits/claude-2026-12-20/ghost-2d-g2d-0008v2-0010-review). All new tests ran under Linux x86-64 on a shared four-core quota, 16 GiB memory limit, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1. No Windows or macOS runs. Use one computational thread per trial. Multiple trials ran concurrently. Counts and error measurements carry more weight than elapsed time here.

## Independent handoff

Claude can use a fresh scratch directory for each study. Inspect the pinned sources and harnesses as data before choosing independent checks. Preserve active work, product branches, PRs, coordination records owned by others and existing evidence. Respond through the two review records on ghost-2d/orchestration. No production approval requested.

1. Reproduce the two short failures and the two false refusals. Confirm the scoped rule keeps the trap and bridge. Challenge it with other multi-region requests at the admission edge. Include backend changes and varying batch sizes. A planning-only repeat at 300 frequencies is sufficient unless testing live behavior.
2. Reproduce HH at 2,304 sides and the two expensive neighbors. Test unfamiliar fit and validation seeds, different counts on inner and outer loops, and a geometry whose smallest equation group can be skipped. Compare to an independent field reference. Check the change in normalization for the dimensionless validation, including an off-sample fault. Report counterexamples even when all residuals pass.

## Quick offline checks

Use the documented Python environment with assertions enabled. In a fresh disposable copy, verify the inventory first. The compression checker uses temporary copies of the compact data to recompute field, trace and residual summary tables. The forecast checker rebuilds summary.csv from JSONL and tests matching outputs.

```sh
sha256sum --quiet --check SHA256SUMS.txt
python3 -B compression/verify.py
python3 -B forecast/summary.py
sha256sum --quiet --check SHA256SUMS.txt
```
