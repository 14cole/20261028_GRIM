# Independent review of PR 11 (thin-gap quadrature in a local panel frame, with an electrical-length limit)

Candidate `codex/ghost-thin-gap-calibrated-frame-2026-12-01` at `31b5c37`, against main `394f782`.
Evidence branch `codex/ghost-thin-gap-validation-2026-12-01` at `ee7772f`.
Plan and pass/fail rules were committed at `927c6b0` (`PLAN.md`) after reading only the production diff and the handoff text, before opening `RESULTS.md`.
Linux, 4 cores, 15 GiB container. I did not run Windows or a 32 GB desktop.

## Verdict

**Accept PR 11.** I found no counterexample.

- No in-range pair returned a wrong block, refused, or ran out of time or memory, other than near-contact pairs that should refuse.
- Every pair over the limit refused immediately, on the same side of the boundary as the mesh qualifier's own arithmetic.
- On a narrow-gap body of my own that main cannot solve, the candidate publishes, agrees with my independent solver to 5e-8, and is unchanged under rotation and translation to the noise of the control.
- Where main publishes, the candidate's fields are identical or differ at 1e-13.

The strongest things I can say against it are small and do not block a merge; see "Remaining weaknesses".

## Production diff

- `_panel_frames` forms foot, signed height and their steps along the outer panel, and the two components of the derivative normal, from the stored endpoints in 70-digit decimal arithmetic. I checked each expression against the code it replaces: the height is `d_y t_x - d_x t_y` as before, and the normal components are passed to `_inner` in the order (perpendicular, tangential) that the removed `m0`, `m1` lines produced.
- The sign for swapped panels (`sigma`) is untouched. The new-set results below cover both length orderings, both observers, independent reversal of each panel, and both derivative conventions.
- The limit uses `abs(complex(k))` times the longer panel's length, and re-decides borderline pairs with a scalar `numpy.linalg.norm`. `panel_qualification` uses the larger of the two adjacent media per panel, so a mesh the solver qualifies cannot hit this refusal.
- The decimal loop runs once per pair in Python: 29 microseconds per pair measured here.
- Permanent tests from a clean export: `tests/test_thin_gap_quadrature.py`, 5 passed, 26 subtests, 7 s. I did not run the rest of the suite.

## Pairs sent directly to `thin_gap_moments`

Reference: my own (60-digit local frame from the stored doubles, graded Gauss; never imports GHOST), converged to 1e-11. A block is correct within 1e-8 on S and K. Each call isolated, 45 s / 3 GB cap.

Two sets: the 995 pairs frozen in the previous review, and 760 new pairs (`pairs2.py`) aimed at this diff: full-circle rotations, length ratios 0.2 to exactly 1, independent reversal, translation 0 / 1e3 / 1e6 panel lengths, |k|L of 0.5, 2, 2.9 and 3(1 - 1e-12), and k proportional to 1, 1-0.1j, 1-0.5j and 1-1j at fixed modulus.

| Set | In range, candidate | In range, main | Over the limit, candidate | Over the limit, main |
|---|---|---|---|---|
| Old, 995 | 411 of 411 correct; 28 near-contact: 19 correct, 9 refused | 324 of 411 correct, 87 failed to return | 556 of 556 refused, slowest 0.11 s | 279 correct, 5 wrong, 271 failed to return, 1 without reference |
| New, 760 | 696 of 696 correct | 559 correct, 137 failed to return | 64 of 64 refused, slowest 0.04 s | 44 correct, 20 failed to return |

- Worst in-range error among the candidate's returns: 3.0e-10 on S, 3.3e-9 on K.
- No regression: every in-range pair main got right, the candidate gets right (341 old, 559 new), plus 89 and 137 more.
- By loss level on the new set (170 / 167 / 181 / 178 pairs) and by translation (238 / 235 / 223): all correct in every group.
- Batch equals single: worst difference 1.7e-19 (old), 9.4e-15 (new). Native equals NumPy kernels bit for bit on all 696 new pairs, with identical statuses on all 760.
- The nine near-contact refusals are overlapping faces spaced 1e-9 of a panel length or less and the touching end-to-end pairs.

Main's failures on the new set include container-pressure kills while whole jobs ran alongside, so its failed-to-return counts are approximate. Its correct counts are not affected.

### Electrical-length cutoff (`cutoff.py`)

120 pairs with |k|L = 3(1 + d), real and three lossy phases, run in process so the message is read.

| d | Pairs | Refused on length | Expected from `float(L) * abs(k) > 3` |
|---|---|---|---|
| -1e-3, -1e-12, -2 ulp | 45 | 0 | 0 |
| 0 (as stored) | 15 | 4 | 4 |
| +2 ulp, +1e-12, +1e-3, kL 30 | 60 | 60 | 60 |

Zero mismatches, native and NumPy. In-range calls return in at most 0.3 s; refusals take 1 ms.

## Whole job on my own narrow-gap body

`body.py: gapped`, 5 GHz, TE and TM, 180 monostatic angles. A conductor quadrilateral in a closed lossy coating (eps 3.2-0.25j, mu 1.2-0.1j) 0.15 to 0.30 mm thick, and a detached lossy bar (eps 5.5-0.6j) with a 22 mm face against the coating's 50 mm face across an air gap opening from 0.10 to 0.22 mm. Placements: O as defined; A rotated 34 degrees and moved (41.3, -27.9) m; B rotated 214 degrees and moved (-3120, 4975) m. Fields at A and B are mapped back to O; the mapping was fixed on a plain conductor with no thin gaps, whose residual is 1.6e-12 at A and 3.0e-10 at B.

Error is the largest complex field difference over all angles, relative to the peak.

| Mesh (fixed cubic, Dense) | Main | Candidate at O | Candidate A vs O | Candidate B vs O |
|---|---|---|---|---|
| 5 PPW / 8 layers, 1,509 panels | O: refused after 181 s, 8.2 GB. A, B: killed at the container limit, 13.6 GB | 40 s, 2.7 GB | 3.9e-12 TE, 4.1e-12 TM | 4.1e-10 TE, 5.1e-10 TM |
| 8 PPW / 12 layers, 1,600 panels | O: refused after 239 s, 9.7 GB. A, B: killed at 13.6 GB | 49 s, 3.0 GB | 1.4e-11 TE, 1.2e-11 TM | 7.6e-10 TE, 5.0e-10 TM |

- Placement independence is at the control's noise, far inside the planned 1e-8.
- Against my Nystrom solver at placement O (order 8, depth 10, 17,224 unknowns): 4.1e-8 TE and 5.3e-8 TM at 8 PPW / 12 layers; 1.2e-7 and 5.4e-8 at 5 PPW / 8 layers. Planned bar 1e-5.
- Automatic, standard target, at O and A: main and the candidate both publish (453 panels, linear), with bit-identical fields. Both are 6.9e-4 TE and 2.1e-4 TM from my solver, which is that target's mesh, not the quadrature.
- 28 pairs reach the routine in these fixed-mesh jobs. Main's refusal is on two short consecutive panels near a coating corner.
- Three alternating fresh-process repeats at O, 8 PPW / 12 layers: main refuses each time after 199 to 209 s at 9.7 GB; the candidate publishes in 41 to 43 s at 3.0 GB.

## Cross-check of Codex's evidence

- **995-pair sweep.** Their counts are mine: 439 in range, 430 returned, 9 refusals, 556 over-limit refusals, 89 pairs recovered from main. Their worst significant-moment K error (6.7e-9) is under their 1e-8 limit; my worst whole-block K error is 3.3e-9.
- **Five-strip job** (their `bench.py`, run here on my exports). 210 panels, 420 unknowns, 5,632 evaluations in 4 calls, 1,408 distinct pairs: reproduced. Candidate against main: 1.76e-13 TE, 1.58e-13 TM (they report 1.77e-13, 1.59e-13). My main run is bit-identical to their archived stock fields.
- **Cost on that job**, four alternating fresh-process pairs pinned to one core, wall seconds: main 22.6, 21.8, 22.4, 24.6 (median 22.5); candidate 23.2, 23.1, 26.1, 24.6 (median 23.9). Peak memory equal. The candidate's median is 6% higher and inside main's range; it was slower in three pairs and level in one. The frame itself accounts for 0.16 s of that (29 microseconds times 5,632). I did not locate the rest; it may be host noise. Codex measured +4.3% the same way.
- **Coated held body.** Their 8.60e-8 TE and 1.05e-6 TM match what I measured for the earlier patch. I did not rerun their block-replacement test, which is the evidence that the TM figure belongs to the mesh.
- **Windows.** Actions run 46680770972 completed with conclusion success on `226e327`, whose `tools/` tree is identical to the candidate's. Read, not rerun.
- I did not open their two result archives beyond `bench/linux-stock-fields.npz`.

## Remaining weaknesses

1. **Behaviour change for coarse meshes.** Main returned a correct block on 44 of the 64 new over-limit pairs and 279 of the 556 old ones; the candidate refuses them all. That is the intent, it is documented in the PR, and only the exploratory runner with the density floor off can reach it. It also removes main's five wrong blocks and several hundred time-outs.
2. **Possible cost of a few percent** on a job dominated by thin-gap pairs (5,632 evaluations in a 22 s job). Not resolved from noise in four repeats here or in Codex's four.
3. **My top-level reference did not fit.** The planned Nystrom level (order 10, depth 14) needs more than the container's memory. I used order 8, depth 10; it differs from order 6, depth 6 by 3.1e-6 TE and 4.2e-6 TM, and from the candidate by 5e-8, so the candidate agreement is tighter than my own reference's demonstrated convergence step.
4. **Main's whole-job comparison is absent** on my body because main cannot solve it at any placement; the field-change check against main rests on Automatic (bit-identical) and the five-strip job (1.8e-13).
5. Geometry stored far from the origin has already lost digits; at 5.8 km the control itself shows 3e-10. The PR says so.
6. Not tested: Windows by me, the 32 GB desktop, Compressed on my body, the full repository test suite.

## Reproduce

```sh
# MAIN = export of 394f782, PR11 = export of 31b5c37 (git archive <rev> tools | tar -x -C <dir>)
cd audits/claude-2026-12-01/pr11-review
python pairs2.py results/fixtures2.npz
MAIN=... PR11=... bash run_pairs.sh            # reference, candidate on both sets, main on the new set; about 2 h, mostly main
python score2.py > results/score2.txt
GRIM_ROOT=$PR11 python cutoff.py
MAIN=... PR11=... bash run_jobs.sh             # whole jobs; run alone, main needs the whole container
MAIN=... PR11=... bash run_jobs.sh timing
GRIM_ROOT=$MAIN python wj.py ref gapped 8 10 results/ref_gapped_8_10     # 13.3 GB
python mapping.py; python jobs_score.py
# five-strip cross-check: Codex's bench/bench.py --root <tree> --out results/strips/<name> [--instrument]
```

Depends on `../guard-review` (pair driver, old fixtures and reference) and `audits/claude-2026-11-30/survey-rebuttal` and `precision-review` (Nystrom solver and GHOST driver) on the same branch. Raw data in `results/`.
