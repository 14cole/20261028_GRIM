# UPD-217, PO Solver: long bodies are checked for shadows at as many points as the limit allows

Commit 716cfdda0a0c98b1b869d9766a851fdf1132bfca, taken by itself. Fault 3 of the [second review of the PO Solver](../../cross_review/results/second_round/po_solver.md).

Above 20,000 pieces of skin, near pieces that face alike share one ray for "does the radar see it". Only about 2,000 rays were left, a tenth of the limit. Now it is as many as the limit allows.

[Rocket with four fins, 72 sides, one bounce, 242 looks](../../cross_review/results/second_round/scripts/po_shadow_rays.py) at elevations 0 and 15 degrees. Looks within 3 dB of GRIM's own answer with pieces a quarter as large, each traced:

| Off the nose | 10 GHz, 3.2 m: before | now | every piece traced | 6 GHz, 3.2 m: before | now | every piece traced |
| --- | --- | --- | --- | --- | --- | --- |
| 0 to 30 | 61% | 71% | 75% | 62% | 58% | 58% |
| 31 to 75 | 69% | 76% | 79% | 78% | 86% | 85% |
| 76 to 105 | 78% | 92% | 94% | 79% | 99% | 99% |
| 106 to 149 | 67% | 72% | 72% | 70% | 79% | 80% |
| 150 to 180 | 89% | 95% | 93% | 95% | 87% | 87% |
| All | 72% | 80% | 82% | 76% | 82% | 82% |
| Rays | 2,157 | 19,984 | 26,632 | 2,157 | 19,984 | 26,632 |

So it is as good as with every piece traced. Where it got worse (6 GHz, near the nose and the tail), tracing every piece is no better: that comes from the size of the pieces.

- A rocket of 6.4 m at 3 GHz with 20,048 pieces, just above the limit: the same as before.
- Meshes of up to 20,000 pieces don't use this code.
- [Time and memory](run_time.py), 13,872 triangles, 37,344 pieces, 120 looks at 10 GHz, one process: one bounce 0.9 to 1.3 s, all bounces 4.9 to 4.0 s, 186 MB both times.

**Result:** right. Merged into `main` as `8545095b` with UPD-219 (`0f3d4736a2cef9204579b771f975a4b0b385be72`) on 2026-12-29. Complete tests of both together on 2026-12-29: [Windows run 52530509688](https://github.com/14cole/20261028_GRIM/actions/runs/52530509688): 103 of 103 test files, 14 of 14 probes, 4,535 random actions (seed 6709) without an error. Linux: 117 of 117 test files and probes, 2,308 recorded results the same as in `main`, none changed; 1,163 random actions on the Plotting tab (seed 6740) without an error. The new test passes on Python 3.11 and 3.13.
