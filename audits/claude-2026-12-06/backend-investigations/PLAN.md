# Plan: five backend investigations on main

Written 2026-12-06 before any run in this folder. Baseline `main` at `414bb11` (PRs #31 and #32 merged), run from a
`git archive` export. Prototypes are overlays on a disposable copy; main is not changed and nothing is integrated.

## What I already know (from earlier runs, disclosed)
- Airfoil 15 GHz (inches), one run on `414bb11`: Compressed on both meshes, 150 s, 1.69 GiB; assembly about 104 s of it;
  quadratic-to-cubic field change 0.0014%.
- Pentagon and both strips stall in Compressed on both or one mesh; chevron, airfoil and the dielectric cylinder do not.
- I have not yet read the Compressed, assembly or mesh-density source beyond what the PR diffs touched.

Common setup: certified Automatic through `run_fresh`, `EFFICIENT_DEFAULTS`, 180 monostatic angles, both polarizations,
one fresh process per run, wall and peak tree RSS sampled from outside, no other heavy job running during timed runs.
Field metric: max over angles of |F - F_ref| / max|F_ref|, TE and TM.

## 1. Where assembly time goes
Question: what inside Compressed assembly costs the time, and is it using the 4 cores?
Method: the solver's own stage timers plus a sampling of CPU time against wall time, on the airfoil (15 GHz) and the
chevron (410 GHz). Profile only; no change proposed unless one stage clearly dominates.
Report: time by stage, CPU/wall ratio, and what I could not attribute.

## 2. Is the starting mesh finer than needed?
Question: can a coarser starting mesh still certify and give the same answer cheaper?
Method: run the stock controller with its starting coarsening raised (8 = stock, then 12, 16, 24) on the airfoil
15 GHz, chevron 410 GHz, dielectric cylinder 100 GHz and the pentagon 500 GHz (13 GiB). The only change is the
starting value; certification, quality gate and thresholds are stock.
Pass, per geometry and setting: the job certifies, and its field is within the solver's own certification tolerance
of the stock result (I will read that tolerance from the source and state it; fields are also reported raw).
Decision: recommend a change only if at least three of the four geometries certify at a coarser setting with at least
25% less wall time and no geometry gets a wrong certified answer. A coarser setting that fails certification and falls
back is counted as a cost, not a pass.

## 3. The Compressed stall
3a. Skip rule. Question: when Compressed stalls on the quadratic mesh and Dense then succeeds, is trying Compressed
again on the cubic mesh ever useful? Evidence: every stalled job in my records, plus the reverse cases. Prototype:
prefer Dense on the cubic mesh after a quadratic stall when Dense is already admitted. Pass: pentagon 13 GiB and tilted
strip 13 GiB publish bit-identical fields with the cubic stall time removed; chevron and airfoil unchanged.
3b. Cause. Question: is the stall a slow-but-converging iteration cut off by the progress rule, or a diverging one?
Method: on a fixed stalling mesh (tilted strip and pentagon, cubic), relax only the progress rule in an overlay and
record the residual per cycle, the final answer against Dense on the same mesh, and the time. Then compare the
recorded inverse and block statistics of a stalling and a non-stalling geometry of similar size.
Pass for "slow but converging": reaches the stock tolerance, fields within 1e-9 of Dense, in less time than the Dense
fallback. Otherwise report what was seen; no recommendation.

## 4. Reuse between the quadratic and cubic solves
Method: read what the cubic solve rebuilds; measure the time of anything rebuildable that depends only on panels.
Recommend only if the measured reusable share is at least 10% of job time; otherwise report as not worthwhile.

## 5. Precision of compressed far blocks
Method: read what precision the stored factors use; measure their share of Compressed memory on the airfoil and
chevron. If double, prototype single-precision storage in an overlay. Pass: fields within 1e-9 of stock, certification
unchanged, peak RSS down by at least 15%. If already single or the share is small, report and stop.

## Honesty rules
- Any run added after this plan is labelled as such. Trial runs used to find settings are labelled exploratory.
- A prototype that needs more than a small overlay is described, not built.
- Host: Linux x86-64, 4 logical CPUs, ~15 GiB. No Windows, macOS or 32 GB desktop.
