# Review of the thin-gap quadrature repair and its translated-panel counterexample

Reviewed: `codex/ghost-transmission-placement-review-2026-12-01` at `0348727`, patch `guard/compensated-frame.patch`, on a disposable export of main `394f782`.
Plan and pass/fail rules were committed (`5b40d6c`, `PLAN.md`) before I opened Codex's result tables. Linux only, 4 cores, 15 GiB. Windows and a 32 GB desktop are untested.

## Decision

**Revise. Do not merge the patch as submitted; do not drop it either.**

- The repair itself is sound: the local frame computed in extended precision is what fixes the refusal, and I could not make it return a wrong block at any panel size a mesh produces.
- The selector is the defect. It chooses the accurate frame by height relative to panel length, but the loss of digits depends on distance from the origin. Codex's counterexample is real and it is not an isolated pair: 94 of 769 ordinary pairs in my set still fail under the patch, all of them outside the selector, all of them correct once the frame is applied to every pair.
- Recommended revision: apply the frame to every pair that reaches `thin_gap_moments` (Codex's all-pair control). It costs about 13% of the routine's own time and nothing measurable in a whole job.
- One condition before promotion: at panels about five wavelengths long the routine can return blocks that miss its 1e-9 target (worst S error 3.7e-6). Stock does this too. The frame turns some of stock's time-outs there into returned, slightly wrong blocks. No mesh GHOST builds has such panels, but nothing in `thin_gap_moments` enforces that. Either confirm the callers can never send such a pair or add a guard.

## What was run

Three source trees: stock (`394f782`), patched (Codex's patch), all-pair (the patch with its selector forced on for every pair).

- **Pairs** (`pairs.py`): 995 panel pairs sent directly to `thin_gap_moments`, each call in its own process with a 45 s and 3 GB cap.
  - 270 translation ladders: end-to-end and overlapping-face pairs, heights 0 to 1e-4 of the panel length, moved 0, 1, 1e2, 1e4 and 1e6 panel lengths from the origin.
  - 700 random draws over shape, panel length 1e-4 to 1e2 m, length ratio, gap, height 0 to 0.04, tilt, translation, rotation, reversal, which panel is the observer, real and lossy k, both derivative conventions, degree 1 and 3, and kL of 0.3, 3 and 30.
  - 20 copies of Codex's counterexample at five origins, two wavenumbers, both conventions.
  - 5 touching pairs that should refuse.
- **Reference**: my own, never importing GHOST. The local frame is formed from the stored doubles in 60-digit arithmetic, then integrated with composite Gauss rules graded toward the near point. Two levels agree to 1e-11 on 989 pairs; the other six are degenerate by construction.
- **Scoring** (`score.py`, `transitions.py`): a returned block is correct if both S and K are within 1e-8 of the reference. Where K is far below S (near-collinear pairs), K is also accepted if its error is below 1e-8 on the S scale; those are listed as "small K".
- **Whole jobs** (`run_jobs.sh`, `jobs_score.py`): the held 3 GHz cubic job at 5 PPW / 8 layers and 8 PPW / 12 layers, and three ordinary jobs timed in fresh processes, three alternating repeats per tree.

## Pair results

### Panels up to half a wavelength (769 pairs, excluding the five touching pairs)

| Tree | Correct | Refused | Out of memory (3 GB) | Out of time (45 s) | Wrong |
|---|---|---|---|---|---|
| Stock | 557 | 59 | 102 | 51 | 0 |
| Patched (selective) | 663 | 41 | 50 | 15 | 0 |
| All-pair | 757 | 12 | 0 | 0 | 0 |

- Stock to patched: 106 pairs go from failing to correct, none the other way.
- Patched to all-pair: a further 94 go from failing to correct, none the other way.
- The 12 all-pair refusals are all overlapping faces spaced 1e-9 of a panel length or less. Those should refuse. The three touching end-to-end pairs also refuse in patched and all-pair; in stock they ran out of time instead.
- Stock's failures are expensive. A refusal takes about 30 s on one core; other pairs run past 3.5 minutes or past 8 GB without an answer. My first run was killed by the container at 14 GB on a single stock call. Total time for the 995 single calls: stock 12,440 s, patched 6,761 s, all-pair 2,925 s.

### Dependence on translation (ladders and random draws, all kL)

| Distance from origin, panel lengths | Pairs | Stock correct | Patched correct | All-pair correct |
|---|---|---|---|---|
| 0 | 197 | 161 | 176 | 178 |
| 1 | 210 | 171 | 186 | 187 |
| 1e2 | 193 | 144 | 168 | 170 |
| 1e4 | 187 | 78 | 122 | 163 |
| 1e6 | 183 | 52 | 94 | 163 |

The all-pair shortfall at every distance is the kL = 30 group below plus the near-touching faces; it does not grow with distance. All 270 ladder pairs are correct under all-pair.

### Codex's counterexample

My own construction of the pair (1 mm source at 219 degrees, 0.6 mm observer, 42 µm axial gap, height 7e-6, both reversed). Its relative height is 9.1e-6, just outside the 7.1e-6 cutoff, so the patch treats it exactly as stock does.

| Origin | Stock and patched | All-pair |
|---|---|---|
| (0, 0) | correct, K error ~7e-13 | correct, ~1e-14 |
| (2, -2/3) m | correct, K error 7.6e-10 | correct, ~1e-14 |
| (3, -1) m | refused at depth 24 | correct, ~1e-14 |
| (30, -10) m | returned; K error 2.9e-8, above target | correct, ~1e-14 |
| (300, -100) m | out of memory or time | correct, ~1e-14 |

Same outcome for real k = 81 and lossy k = 126.2 - 4.2j and for both derivative conventions. This confirms Codex's finding and extends it: the failure worsens steadily with distance, and at (30, -10) m stock and the patch return a K block that misses the target without refusing (it is tiny in absolute terms, 2.9e-8 of an already small K).

### Five-wavelength panels (kL = 30, 221 pairs)

| Tree | Correct | Wrong | Refused | Out of memory | Out of time |
|---|---|---|---|---|---|
| Stock | 61 | 5 | 31 | 17 | 106 |
| Patched | 95 | 7 | 28 | 8 | 81 |
| All-pair | 124 | 9 | 24 | 0 | 62 |

- Every wrong block in the whole study is in this group. Errors are 1e-9 to 3.7e-6 on S; the worst K errors are on blocks whose K is negligible beside S.
- Against stock, the patch fixes 2 wrong blocks and returns 4 wrong blocks where stock had failed to return. All-pair fixes 4 and adds 8. Per-pair detail is in `results/transitions.txt`.
- My plan said "zero new wrong blocks, else reject". Read literally, both variants trip it. I am not rejecting on it because the cause is the routine's error estimate on panels many wavelengths long, which stock shares, and because no GHOST mesh produces such panels (5 PPW gives kL about 1.3). It is the reason for the condition in the decision.

### Identities

- Unselected pairs: 424 returned in both stock and patched, all bit-identical. Six unselected pairs differ only in how they failed (time versus memory under load).
- Batch versus single: every pair that returned singly returned identically in shuffled mixed batches (worst difference 9e-17), in all three trees.
- Native versus NumPy kernels: bit-identical on every pair both returned (patched and all-pair, every third pair).

## Whole jobs

Held body, 3 GHz, cubic panels, 180 angles, both polarisations. Error is the largest complex field difference over all angles, relative to the peak.

| Job | Stock | Patched | All-pair |
|---|---|---|---|
| 5 PPW / 8 layers (511 panels, 2,374 unknowns) | refused after 46 s, 2.2 GB | 5.9 s, 453 MiB | 5.4 s, 453 MiB |
| ... against my Nyström reference | | 8.60e-8 TE, 1.05e-6 TM | identical to patched |
| ... against the 8 PPW / 12 layer solve | | 7.39e-8 TE, 1.01e-6 TM | identical to patched |
| 8 PPW / 12 layers (621 panels) | 6.6 s | 7.0 s, bit-identical | 6.8 s, bit-identical |

These match Codex's reported figures exactly. My plan asked for 1e-6 at every angle; TM at 1.05e-6 misses that by 5%. That is the 5 PPW mesh's own discretisation error (the 8 PPW control is at 4.1e-8), not a quadrature error, and I do not count it against the patch. The repaired job sends four pairs to the routine in two calls; the frame takes 0.4 ms.

Fresh-process cost of ordinary jobs, three alternating repeats, wall seconds (median):

| Job | Stock | Patched | All-pair | Pairs sent to the routine |
|---|---|---|---|---|
| Mixed-material body, 24 GHz, Compressed, 4 threads | 108.5 to 122.7 (112.6) | 112.8 to 119.1 (117.0) | 112.8 to 117.3 (112.8) | 0 |
| Two coated shells, 2,797 fine facets, 10 GHz | 22.6 to 24.3 (22.7) | 23.3 to 23.7 (23.4) | 21.9 to 24.9 (23.1) | 0 |
| Held, Automatic, standard | 2.1 to 2.3 | 2.3 | 2.1 to 2.5 | not counted |

Fields are bit-identical across the three trees in every repeat, and peak memory is unchanged. Every patched and all-pair median sits inside stock's range, which is the plan's acceptance rule; since these jobs never call the routine, that is host noise, not cost.

Because ordinary jobs do not exercise the routine, I priced it directly (`batch_cost.py`): 2,000 ordinary thin-gap face pairs, heights 0.005 to 0.04 of the panel length, one call, five timed repeats, twice.

| Tree | Median seconds per call |
|---|---|
| Stock | 0.72, 0.71 |
| Patched | 0.68, 0.70 |
| All-pair | 0.81, 0.79 |

All-pair adds about 13% to the routine (roughly 45 µs per pair, a Python loop over pairs) and agrees with stock to 1e-14 on these pairs. A body would need tens of thousands of thin-gap pairs for that to reach one second.

## Cross-check against Codex's archive

- The translated-pair refusal at (3, -1) m on main and the patch, and its repair by forcing the frame, reproduce with my own driver and reference.
- The held 5 PPW / 8 layer field errors (8.60e-8, 1.05e-6), panel and unknown counts reproduce to the digit.
- Codex's all-pair cost on a mixed batch (within a few percent of the selective patch) is consistent with my 13% on ordinary pairs, where the selective patch does no extra work.
- I did not rerun Codex's scripts; agreement above is between their written figures and my independent runs.

## Not done

- Stock with NumPy kernels: the pass was cut off by the two-hour background limit and not restarted.
- A whole job with many thin-gap pairs. None of my bodies has one; the routine was priced directly instead.
- The oblique 19/20 PPW and screened magnetic tooth fixtures (item 3 of the handoff) were not rescored.
- The selective near-gap refinement lead (item 4) was not looked at.
- A scale-aware selector was not tried; all-pair is cheap enough that I see no reason to keep a selector.
- The plan's per-moment score (worst single moment against its own magnitude) was not computed; blocks were scored whole.
- Deviations from the plan: the per-call caps (45 s, 3 GB) were added after stock exhausted the container; NumPy kernels ran on every third pair; kL = 30 reference integrals use higher Gauss orders (30 and 40) than the plan's 12 and 16; translation invariance is judged against a reference built from each translated pair's stored doubles, because rounding the coordinates changes the geometry itself.

## Reproduce

```sh
# STOCK = export of main 394f782; PATCHED = STOCK with guard/compensated-frame.patch applied
# (git -c core.whitespace=cr-at-eol apply); ALLPAIR = PATCHED with
# "close = np.ones_like(close)" added after the selector line in _collinear_frames.
cd audits/claude-2026-12-01/guard-review
python pairs.py make results/fixtures.npz
STOCK=... PATCHED=... ALLPAIR=... bash run_pairs.sh     # reference, then the three trees; about 2.5 h on 4 cores
python score.py > results/score.txt; python transitions.py > results/transitions.txt
STOCK=... PATCHED=... ALLPAIR=... bash run_jobs.sh      # whole jobs and timing; about 25 min
python jobs_score.py
GRIM_ROOT=$ALLPAIR python batch_cost.py results/batch_allpair_1.json
GRIM_ROOT=$PATCHED python count.py results/count_held58.json ../../claude-2026-11-30/survey-rebuttal/job.py ghostfix held - 3 5 8 /tmp/out
```

Raw results are in `results/`: per-tree `.npz` blocks and statuses, `score.txt`, `transitions.txt`, job fields and timing records.
