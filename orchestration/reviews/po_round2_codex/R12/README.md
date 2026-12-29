# PO SOLVER CROSS REVIEW 2 (Codex): R12

**Verdict.** The six-file review took a median 6.90 seconds (0.115 minutes) with all transfer checks passing, and the three repeated actions accounted for a median 1.36 seconds (0.023 minutes) per session.

## File review in Qt

All six sessions used GRIM application revision `c7edff98ee165cc1e925faa015015b7656e497e1`. Codex generated six nonphysical [R13 fixture files](../R13/window_check.py) per session in separate folders. Three sessions used the same basename and three used distinct names. Each ran in its own process with fresh settings, alternating which naming scheme ran first in each pair. File creation immediately before the timed review likely warmed the filesystem cache.

| Stage, median wall seconds | Same basename | Distinct names |
| --- | ---: | ---: |
| Open window and PO Solver | 1.37 | 1.25 |
| Open six files and select cut | 0.95 | 1.03 |
| Plot B through F | 0.98 | 0.78 |
| Repeat B through F | 0.72 | 0.56 |
| Select A and plot it | 1.27 | 0.82 |
| Repeat A | 0.46 | 0.23 |
| Send A to Assembly | 1.89 | 1.24 |
| Repeat Assembly | 0.72 | 0.46 |
| **Session total** | **8.66** | **6.26** |
| Session range | 6.03–12.42 | 6.11–7.54 |

Individual stage medians need not add up to the median total. The ranges overlap, and three sessions per group on a shared host cannot establish a speed benefit from renaming. Every repeat took less time than its initial action in the same session. Peak resident memory ranged from 276.4 to 279.1 MiB across the six sessions. The six uncompressed archives totaled 13.23 MiB per session.

The timer starts at Qt application creation. After opening the six archives in PO Solver, the test chooses both channels. The five-run limit requires two transfers to see all six. The test plots B through F twice, then A twice, and sends A to Assembly twice. Each action includes returning to PO Solver where needed. The script waits for import and handoff timers and processes Qt events. The total sums wall time for the actions and excludes Python imports, fixture generation, test instrumentation between actions, checks, closing and human input.

## Checks

- All six paths remained distinct. Repeat transfers left the row count unchanged at five for B through F and six after A.
- Each archive held 360 × 4 × 50 × 2 = 144,000 complex samples. All 864,000 samples per session and their axis labels matched the original sequences exactly. All six file hashes stayed unchanged.
- The 24 displayed curves per session were compared one to one against the generated sequences at the 3 GHz and 1° entries. All 360 x coordinates per curve matched exactly. The absolute y tolerance was 0.000000001 dB. Both Assembly actions picked A. These numbers test data transfer only. Synthetic sequences cannot establish physical accuracy.

## Scope and repeatability

This measures opening existing response archives and using the window. The script keeps the fixture meshes out of the lookup path to exclude the automatic mesh survey. No study, solve, geometry build, optimization or Windows test was performed. These timings do not establish a ranking of solver changes or savings for a complete study.

Linux Qt offscreen, Python 3.12.14, PySide6 6.11.1, NumPy 2.4.6 and Matplotlib 3.11.2 ran on a shared AMD EPYC 9V74 guest with a four-CPU quota and 16 GiB memory limit. Load varied. Memory is the highest of the process resident samples at stage boundaries and Linux's process high-water mark through the last action. It includes Python, imported libraries and setup, excludes other processes and ends before the final numerical checks.

Run from the review branch with GRIM dependencies installed.

`python orchestration/reviews/po_round2_codex/R12/time_window.py`

[Script](time_window.py) · [Six sessions and summaries](observed.json)
