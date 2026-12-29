# UPD-207, FREDDY: the three findings of the third review round

Commit fbd8105bc3f4e1471fe1f6919f4b1e5111892e84, reviewed together with UPD-204 to 206 on `main` f52955c4 (tree 8bbec8b6930450850a1a5bb063cc37c64050378b). [The findings](../../cross_review/results/third_round/freddy.md).

| Check | `main` | with UPD-207 |
| --- | --- | --- |
| Phase branch of thick Debye dielectrics, 970 samples ([script](../../cross_review/results/third_round/scripts/freddy_branch_debye.py)) | 80 wrong, 8 without a note | 0 |
| Magnetic samples with a resonance, 873 samples ([script](../../cross_review/results/third_round/scripts/freddy_branch_resonant.py)) | 100 wrong | 14 wrong, all with a note |
| Random samples without noise and with 0.002 and 0.01 ([script](../../cross_review/results/second_round/scripts/freddy_sparameters.py), seed 22): wrong without a note | 144 of 55,951 | 70 of 26,271, the same share |
| Reflection between the exported rows, stacks with a sheet of 0.3 to 1,000 ohm/sq ([script](../../cross_review/results/third_round/scripts/freddy_rows_sheets.py)) | 22 of 4,115 off by more than 0.0105, up to 0.021 | 0 of 2,053, at most 0.0100 |
| Rows of 2,719 random stacks ([script](../../cross_review/results/second_round/scripts/freddy_solver.py), seed 4) | | at most 0.0100, as FREDDY says |
| IBC Batch with a stop of 1e30 or 1e999, or a step of 1e-40 | an error that nothing caught | "Setup changed since this run." |

The rule for the phase branch is better than the orchestrator's trial: it weighs gain, closeness to μ = 1 and the delays together, so a sample placed 0.2 to 0.3 mm off keeps its right branch.

**Known limit, in the README:** near a strong magnetic resonance a wrong branch can still win.

**Result:** right. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `eee1dcf7` on 2026-12-29.
