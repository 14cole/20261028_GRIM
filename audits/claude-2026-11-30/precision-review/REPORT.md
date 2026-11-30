# Independent review: small-job precision policy, corner-spacing check, first-order quadrature repair

Reviewed: `codex/ghost-automatic-precision-2026-11-30` at 1ecee22; repair at f46096f. Baseline: main at 0ebf027
(no production file differs between 0ebf027 and 1ecee22). Main was not changed.
Part 1 was written before Codex's FINDINGS.md, reports or archived fields were opened; the plan in `PLAN.md`
was committed before that as well (9aa8dec). Part 2 is the cross-check.

Host: Linux container, 4 cores at 2.3 GHz, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, 2 BLAS threads.
**Not tested: Windows, and a physical 32 GB desktop.**

## Decisions

| Item | Decision |
|---|---|
| First-order quadrature repair (f46096f) | **Integrate.** It is a correctness fix for inputs that never return on main; it leaves ordinary results unchanged to 7e-14. Independent of everything below. |
| Small jobs at tight targets: publish third order after a second/third-order check (route B) | **Pursue as the replacement for the first-order pair when the target is below about 1e-3.** No wrong publication in 212 attempts. Costs about 1.7x the wall time and 1.2x the RAM of the shipping small-job path. |
| Small jobs: publish fine second order after a second-order mesh refinement (route A) | **Stop.** Seven wrong publications at 1e-4 on four fixtures. |
| Shipping first-order pair with the six limits at 1e-4 | **Not supported.** Wrong publications on two fixtures (up to 1.6x the target); at 1e-3 none found, one undecided at the limit. |
| Corner-spacing check, all-sides form | **Use it as a filter on user grading, not as an accuracy claim.** It passed no grading that was worse than the ungraded input. It does discard useful grading, and it cannot stand in for the policy: a graded input that passes it was still published wrong by the shipping first-order pair at 1e-4. |
| Corner-spacing check, majority form | **Stop.** It passes graded inputs that the shipping path then publishes wrong. |
| Conditioning gate | **Keep.** It is the only thing that stops deep grading on these bodies, and it does so after the solve has been paid for. |

Accuracy, RAM and time, separately:

- Accuracy: route B is the only one of the three with no wrong publication. Grading that passes the all-sides
  check improved the error by 2x to 100x.
- RAM: route B 1.08x to 2.1x the shipping small-job peak (median 1.17x; largest observed 419 MiB). Nothing here
  approaches a desktop limit. Grading changes peak RAM by less than the choice of route on small jobs; at 15 GHz
  it cut it (see the earlier study).
- Time: route B 1.0x to 2.2x shipping (median 1.7x; 0.7 to 6 s per job here). A refusal costs the same as a
  publication.

# Part 1. Independent findings

## 1. What was run

Fixtures (mine; `fx.py`): `notch` (conductor with a reentrant corner, 3 GHz), `twin` (two conductors 0.3 mm
apart, 4 GHz), `coated_tri` (coated triangle, eps 4-0.4j, 3.5 GHz), `junction` (two-media coated wedge with
material junctions, 3 GHz), `diel_pent` (dielectric pentagon, 5 GHz), and from my earlier study `wedge`, `gap`
(0.5 mm coated gap), `mixed25`, `mixed15`. 180 monostatic angles, both polarizations, complex amplitude.
Error = max over angles |F - F_ref| / max |F_ref|, per polarization.

References and their uncertainty (TE / TM): notch 8.6e-6 / 9.4e-6 and coated_tri 5.3e-6 / 7.0e-6 (GHOST third
order on two graded meshes plus my Nyström code; the finest of the two codes agree to 3e-7 and 2e-7); wedge
1.1e-6 / 5.2e-7, gap 1.9e-6 / 3.8e-6, mixed25 4.4e-6 / 1.9e-6, mixed15 1.3e-5 / 2.8e-6 (earlier study, two
codes); junction 9e-8 / 6e-8 and diel_pent 3.5e-7 / 5.1e-7 (GHOST only, two graded meshes); twin 4.0e-5 /
1.4e-7 (GHOST only, uniform family 80/160/320 points per wavelength). All are admissible (uncertainty at most
0.2 x target) at both targets except twin at 1e-4.

Policy: six limits scaled from the target t as in Codex's `solve.py --six-limits` (complex max t, complex RMS
t/2, RMS dB 20t, max dB 100t, phase RMS 200t deg, phase max 1000t deg), refinement factor 1.5, strict quality
gate with the condition estimate on.

Routes (`routes.py`):
- **S** shipping Automatic unchanged. On these inputs it stays on the first-order pair and the user receives the
  fine first-order field.
- **A** second order on the submitted density and on the 1.5x density; the user receives the fine second-order field.
- **B** second and third order on the submitted mesh, compared by the shipping pair decision; the user receives
  the third-order field.

Outcome of each attempt: refused; correct (error + uncertainty <= target); wrong (error - uncertainty > target);
otherwise undecided.

## 2. Policy: wrong publications and refusals

Sweep (`sweep_policy.py`): 8 fixtures x 12 densities (6 to 40 points per wavelength, so legal low densities are
included) = 96 attempts per route and target.

| Route | 1e-3 correct / refused / undecided / wrong | 1e-4 correct / refused / undecided / wrong |
|---|---|---|
| S (fine first order) | 66 / 29 / 1 / 0 | 12 / 82 / 0 / **2** |
| A (fine second order) | 82 / 14 / 0 / 0 | 44 / 42 / 3 / **7** |
| B (third order) | 82 / 14 / 0 / 0 | 47 / 49 / 0 / **0** |

Fresh-process jobs (`job.py`, 10 fixture/encoding pairs including notch at 8 points per wavelength and with a
fixed count of 8 per edge): S 5 correct, 4 refused, 1 undecided at 1e-3 and 1 correct, 8 refused, 1 wrong at
1e-4; A 8 / 2 refused at 1e-3 and 4 correct, 5 refused, 1 undecided at 1e-4; B 8 / 2 refused at 1e-3 and
5 correct, 5 refused at 1e-4. No wrong publication by A or B in these jobs.

Wrong publications at 1e-4:
- S: mixed25 at 20 and 24 points per wavelength, 1.6e-4 and 1.3e-4 (TE), with a measured change of 9.0e-5 and
  7.1e-5.
- A: notch at 14, 16, 18 (1.5e-4, 1.3e-4, 1.1e-4); junction at 12, 14 (1.3e-4, 1.2e-4); wedge at 16 (1.1e-4);
  mixed25 at 10 (1.2e-4). Undecided: notch 20, gap 16, mixed25 12 (all within 2% of the target).

Why A fails and B does not: the pair decision bounds the change between the two solutions, not the error of the
one published. Over all publications the error of the published field divided by the measured change was at
most 1.96 for S, 1.85 for A, and 1.21 for B (median 0.83). With a 1.5x mesh refinement on a body with corners
the fine solution is still about as far from the answer as the two solutions are from each other; a
third-order solution on the same mesh is much closer to the answer than the second-order one, so the change
measures the second-order error. B's worst published error was 0.87 of the target.

On B's 1.21: the change limit is not a bound on B either. A policy that claims a target should require the
measured change to be at most about 0.8 of the target, or state the target as the change limit and not as an
error bound.

`twin` (0.3 mm between two conductors): every route refused at every density and both targets, 72 attempts.
Nothing was published, so nothing was wrong, and no route serves this body.

What the evidence supports: route B at 1e-3 and 1e-4 on single bodies with corners, coatings, material
junctions and a 0.5 mm coated gap, 6 to 40 points per wavelength, electrical size up to about 2 wavelengths
(15 GHz mixed excluded from the sweep). Not covered: two separate conductors with a narrow gap (always
refused), curved boundaries, resonant cavities, bodies larger than these, 1e-4 for `twin`. To call a target
supported beyond this I would want the same zero-wrong count on curved and multi-body fixtures with two-code
references, and at least one body near an interior resonance.

## 3. Policy: cost, every attempt charged

Fresh process per attempt, wall time including imports, peak RSS of the process (`results/scored.json`).

| Route | Sum of wall, 10 jobs, 1e-3 / 1e-4 | Peak RSS median / max | Wall vs S, min / median / max | RSS vs S, min / median / max |
|---|---|---|---|---|
| S | 11.3 s / 11.9 s | 148 / 202 MiB | 1 | 1 |
| A | 20.5 s / 23.1 s | 170 / 410 MiB | 1.24 / 1.67 / 2.57 | 1.03 / 1.17 / 2.04 |
| B | 20.6 s / 20.9 s | 172 / 419 MiB | 1.03 / 1.70 / 2.19 | 1.08 / 1.17 / 2.08 |

Single timing runs. Refusals cost as much as publications (the refusal is decided after both solves).

## 4. Corner-spacing check

The check (`guard.py`, my reimplementation from Codex's `preflight.py`): build the first Automatic mesh without
solving; for every protected vertex and every panel leaving it take the first panel length; a graded input
passes "all sides" if none is longer than on the ungraded input, "majority" if at most half are.

Realized meshes: on ungraded input GHOST's own corner grading already gives short first panels. Shallow user
grading (1 to 4 layers at ratio 0.5, more at ratio 0.7) makes some first panels longer, because the user's
break points replace GHOST's. On the small first-order bodies 1 to 5 of 10 to 34 first panels grow, by 1.04x to
1.96x. On mixed15, which goes to the higher-order path, 24 to 38 of 40 grow, by up to 8x. Deep grading makes
every first panel shorter (down to 1e-3 of ungraded and below).

Sweep (`sweep_grading.py`): gap, junction, coated_tri, notch, mixed15; ratios 0.3, 0.5, 0.7; 1 to 16 layers;
route S; 1e-3 everywhere, also 1e-4 on gap and junction. 30 of these inputs never returned on main (section 5);
they were rerun on the repaired tree and are included below, marked (repaired).

Harmful grading (error above 1.25x the ungraded error) and wrong publications the all-sides check catches:
- mixed15, 1e-3: ratio 0.5 with 1 layer (7.0e-4 against 4.9e-4) and 4 layers (1.3e-3, **wrong**, first panels
  up to 6.5x longer); ratio 0.3 with 3 layers (7.6e-4); ratio 0.7 with 6 layers (6.9e-4) and 8 layers (1.2e-3,
  **wrong**).
- mixed15, 1e-4 (fresh-process jobs): 2 layers, 4.4e-5 against 2.8e-5 at 57.5 s and 2.6 GiB against 30.2 s and
  1.28 GiB; 4 layers refused after 90.7 s and 2.6 GiB. Both fail the check before any solve.
- coated_tri, 1e-3: eight shallow-graded inputs published 1.0e-3 to 1.1e-3 (**wrong** by up to 10%; the ungraded
  input is itself at 1.00e-3). All fail the check.
- junction, 1e-4: ratio 0.5 with 3 layers published 2.7e-4 (**wrong**, 2.7x the target). Fails the check.
- gap, 1e-4 (repaired): ratio 0.3 with 3 layers published 1.5e-4 (**wrong**). Fails the check.

Harmful grading that passes the all-sides check: **none found** in 161 graded sweep attempts (123 published) and 32 fresh-process graded jobs.

Beneficial grading (error below 0.8x ungraded) the all-sides check discards: gap ratio 0.5 with 4 layers
(1.8e-4 against 2.8e-4), ratio 0.3 with 2 and 3 layers, ratio 0.7 with 6 and 8 layers; junction ratio 0.5 with
4 layers, ratio 0.3 with 2, ratio 0.7 with 6; notch ratio 0.3 with 3 and ratio 0.7 with 6; mixed15 ratio 0.5
with 3, 6 and 8 layers, ratio 0.3 with 1 and 4, ratio 0.7 with 1, 2 and 12. Most of these gains are 20 to 45%.
The costly one is mixed15 with 8 layers: 5.6e-5 against 4.9e-4, and at 1e-4 it is within target in 10.8 s and
717 MiB against 30.2 s and 1.28 GiB ungraded; it fails because 4 of 40 first panels are up to 1.16x longer.

Beneficial grading that passes: every published all-sides pass. Examples at 1e-3: gap 8 layers 1.2e-5 against
2.8e-4; junction 8 layers 4.2e-6 against 2.2e-4; coated_tri 12 layers 4.4e-5 against 1.0e-3; notch 16 layers
2.5e-5 against 4.0e-4; mixed15 12 layers 3.7e-6 against 4.9e-4. Gap and junction with 8 layers publish
correctly at 1e-4, where the ungraded inputs are refused.

Two limits of the check:
- **It is not a policy.** junction at ratio 0.3 with 3 layers (repaired tree) passes the all-sides check with
  every first panel shorter, is 1.7x more accurate than ungraded, and the shipping first-order pair publishes it
  at the 1e-4 policy with error 1.25e-4: a wrong publication. The check answered its own question correctly.
- **The majority form is unsafe.** It passes all eight wrong coated_tri publications, the wrong junction
  publication at 2.7e-4 and the wrong gap publication above.

Check passes, conditioning gate refuses: junction ratio 0.5 with 12 and 16 layers (condition 1.7e6 and 3.4e7),
ratio 0.3 with 8 (repaired) and 12 layers (4.1e6, 6.7e8); mixed15 ratio 0.5 with 16 layers (2.2e6) and ratio
0.3 with 12 (4.5e7). The check cannot see this: every first panel is shorter. Cost of the fallback: on junction
1.6 s refused plus 1.5 s for the ungraded rerun; on mixed15 16 to 17 s refused plus the ungraded job (3.8 s at
1e-3, 30 s at 1e-4). mixed15 with 12 layers passed the gate at 1.0e6, at the limit. The gate stays.

`twin`: the check passes every depth and every route refuses every depth; grading does not rescue the narrow
gap between two conductors.

## 5. First-order quadrature repair (f46096f), judged on its own

The patch changes only `tools/GHOST/ghost_backend/twod/operators.py`: for near pairs with the double layer, the
pair is expressed once in the frame of the differentiated straight panel, so that its normal coordinate is
exactly zero instead of a rounded difference. Single-layer-only assembly and far pairs are untouched. I read
the patch and found no defect.

Against the criteria fixed in the plan:

1. Inputs that never return. Four steep-graded first-order inputs (wedge at 2.5 and 15 GHz, 2 and 4 layers at
   ratio 0.17): main gives no result in 300 s; the repaired tree finishes in 1.5 to 2.0 s, passes the quality
   gate, with errors 1.1e-3 to 2.4e-3, the same as the ratio-0.5 neighbours (2.1e-3 to 2.5e-3). In the grading
   sweep 30 of 151 inputs never returned on main within 120 s (420 s for mixed15), and not only steep ones:
   ratio 0.7 with 2 to 16 layers on gap and junction also never returns. All 30 finish on the repaired tree, in
   0.5 to 3.9 s (37.9 s for mixed15). **Met.**
2. Ordinary first-order runs: 10 cases, fields changed by at most 6.8e-14 of peak (limit 1e-8); the four
   ratio-0.5 graded cases by at most 3e-14. **Met.**
3. Time, 5 repetitions each with nothing else running: median ratio repaired/main 0.93 to 1.10 (worst: gap
   1.097, notch 1.084, wedge 1.080, all on runs under 1.2 s where the spread between repetitions is of the same
   size); sum of medians main 14.62 s, repaired 14.67 s; the largest case, 8.7 s, is 1% faster. **Met, narrowly on
   three sub-second cases.**
4. Codex's bounded regression: main 6 passed, 12 failed ("more than 325 quadrature boxes for a smooth separated
   pair", 341 boxes); repaired 18 of 18 (5 boxes). The repository has no GHOST test suite to run. **Met.**

Consequence for the other decisions: the repair removes a hang, and with it more graded inputs reach the
policy. One of them is the wrong publication in section 4. That is an argument about the policy, not against
the repair.

## 6. Deviations from the plan, and limits

- `twin` reference: corner-graded third-order meshes converged poorly across the gap in TE, so the reference is
  the uniform family; it is not admissible at 1e-4. No conclusion depends on it (everything is refused).
- The six-limit scaling is Codex's; I did not choose my own.
- junction, diel_pent and twin references are single-code.
- wedge, gap, mixed25 and mixed15 are from my earlier study, not withheld. The handoff text disclosed four of
  Codex's results before the plan was written.
- The grading sweep grew beyond the planned five depths (three ratios, nine depths) and added coated_tri and
  notch; the patched rerun of stalled cases was not planned.
- Timings are single runs except the repair comparison. A first run of the repair comparison overlapped with
  another job and is not used for timing (`results/p1b` keeps its fields; `results/p1c` is the clean rerun).
- mixed15 with graded input sometimes stays on the first-order path and sometimes moves to the higher-order
  one; rows are reported as they ran.

## 7. Reproduce

```
export S=<scratch>; git archive 0ebf027 | tar -x -C $S/main0e          # baseline
cp -r $S/main0e $S/main0e_p1; (cd $S/main0e_p1 && patch -p1 < <candidate.patch from f46096f>)
cd audits/claude-2026-11-30/precision-review; export GRIM_ROOT=$S/main0e OPENBLAS_NUM_THREADS=2
python references.py; python twin_ref.py         # results/ref
bash run_policy.sh; python score.py              # results/policy, results/grading, results/scored.json
python guard.py                                  # results/guard.json
python sweep_policy.py                           # results/sweep_policy.json (+ fields .npz)
bash run_sweep_grading.sh                        # results/sweep_grading.jsonl
GRIM_ROOT=$S/main0e_p1 bash run_sweep_grading_patched.sh
MAIN=$S/main0e PATCHED=$S/main0e_p1 bash run_p1.sh; MAIN=... PATCHED=... bash run_p1_plain.sh; python score_p1.py
```

Raw angle fields: `results/policy/*.npz`, `results/grading/*.npz`, `results/sweep_policy_fields.npz`,
`results/p1b`, `results/p1c`. Literal inputs: the `.geo` beside each job. Per-process wall time and peak RSS:
the `.json` beside each job.
