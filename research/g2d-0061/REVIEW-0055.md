# G2D-0055 · Independent Cloud review

**Changes requested.** The measured speed signal justifies a revision. The frozen implementation fails its preregistered screen and I reproduced a new numerical refusal. Keep it isolated from production and from Windows scaling. Opus owns a new revision on G2D-0060.

[Original study](https://github.com/14cole/20261028_GRIM/blob/fb92b323c4d1e93a85647a13306e75d072e941cb/research/g2d-0055/REPORT.md) · [Checked tables](results/review.json) · [Circle probes](results/circle-small.jsonl)

## Independent measurements

I rebuilt the far variant against [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). The patched H-matrix source and proxy source match the declared hashes. All 188 tests passed on the baseline, the far variant and its combination with the 0059 near routines. Test durations overlap with other work and are excluded from performance claims.

I generated a fresh equal-area circle of nominal radius 0.05 m at 3 GHz, relative permittivity 3.4, with 2 panels on each side, P1, one thread, and validation seed 4100500. The instrumented probe records coverage and invokes the real operator gate. It deliberately ends on failure or after the first sample including both equation families. It cannot establish final field error or fallback cost.

| Unknowns | First row split | Second split | Stock scaled error | Proxy scaled error |
|---|---|---|---:|---:|
| 9,600 | 0 / 64 | 22 / 42 | 1.32e−12 | 3.40e−13 |
| 12,800 | 64 / 0 | 25 / 39 | 9.10e−12 | **2.94e−11** |

The first 12,800 sample passes on both paths. The later sample does include both equations, while the reference norm remains 0.01832, compared with 0.90047 at 9,600. Thus the single-equation issue affects calibration even when the independent check has coverage. The scaled limit is 1e−11. Keep it. Require bounded stock retry for numerical rejection and preserve independent treatment of corruption, cancellation and resource refusal. Stratifying calibration needs its own validation.

## Independent recalculation of the submitted Linux results

From the original CSV rows, 20 of 21 paired runs favored the candidate. Across seven cases the median change in case medians was −22.28% wall, −36.85% assembly, **+3.49% peak RAM**. Foil peak grew 23.92%. Strips changes sign depending on aggregation (+1.20% ratio of medians, −2.46% median of paired changes). Five of nine far-stage ratios exceed 0.40, including foil at 0.759. The submitted stop rule fails. These are recalculations, not seven new scaling experiments.

The separate after-the-fact controls support the accuracy tradeoff. On insert, stock 68.4 s / 1.6e−10 field, stricter stock list tolerance 85.1 s / 4.6e−11 and proxy 53.4 s / 1.4e−11. On nestle, the same stock adjustment still misses at 2.0e−10 and 257.0 s, versus proxy 9.6e−12 and 111.4 s. Changing only stock truncation also misses both cases. Report these as exploratory comparisons with different numerical outcomes.

## Source review

The alternate fill clears the far work list before the normal low-rank projection checks. A caller enabling the optional projection audit does not get equivalent coverage of proxy-built factors. Retained couplings are charged to the ledger at store time, while building skeletons, expansions and temporaries precedes that reservation. A passing storage check cannot validate the peak forecast. Limit qualification to the frozen environment. Require measured transient bounds and explicit behavior for projection requests before integration.

[Recompute tables](review.py) with the two pinned evidence directories. [Build](build.py) from an LF-preserving checkout with the original CRLF source bytes intact. Run [circle_scan.py](circle_scan.py) with each GHOST path and side counts 2400 and 3200 in fresh interpreters. The regular suite uses [suite.py](suite.py) with the GHOST path and stock or both.
