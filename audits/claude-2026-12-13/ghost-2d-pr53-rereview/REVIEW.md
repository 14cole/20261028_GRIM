# Re-review of GHOST 2D PR #53 at e379f735 (against the previously reviewed 8c9a8199)

Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Windows and macOS not run here;
hosted Windows run 49110021855 is green for this head. PR is draft, mergeable, base main a73f6702.
No product branch was changed. Parameter variations are in-memory patches in `scripts/hx.py`.
Runs in this pass shared the machine (up to four at a time), so seconds are indicative only; ranks, storage and
peak memory are not affected by that.

## Verdict

**No merge blockers. Ready to merge as an opt-in experiment with the default left at `standard`.**
H2 from the first review (stacked slabs) is fixed. Contact ordering should still not become the default yet
(reasons under "Remaining, non-blocking").

## What changed

* `_extended_contact`: the earlier count test plus a continuity test - matched neighbours on each side must span ten
  reaches along the cut with no gap above one reach.
* Veto: a middle child is only formed if neither of its two new boundaries is itself an extended contact; otherwise the
  standard order is returned untouched (ties are sorted on a copy).
* `GHOST_HMATRIX_EXPERIMENT` is validated in `validate_options` (my L2).
* `slabs4` benchmark case and `--check-contact-rank`; three new unit tests; documentation of scope, of the forecast
  caveat (my H1) and of the audit criteria.

## H2: stacked slabs (inverse maximum rank)

| Unknowns | standard | contact at 8c9a8199 | contact at e379f735 | inverse MB standard / new contact |
|---|---|---|---|---|
| 2,316 | 134 | 168 | **134** | 68 / 68 |
| 5,276 | 151 | 292 | **151** | 203 / 197 |
| 14,192 | 312 | 639 | **312** | 802 / 731 |
| 28,248 | 556 | 1,169 | **556** | 2,236 / 1,932 |

At 28,248 unknowns: peak 3,950 MiB (standard 4,157), sampled backward error 7.5e-14, one factorization per
polarisation, no fallbacks. Dense-LU audits at 2,316 and 5,276 unknowns in contact and both modes: all-row backward
error at most 2.1e-13, field within 9.2e-11 of the dense peak.

Eleven further stacks (3, 5, 6 and 8 slabs, no lateral offset, rotated 90 degrees, thin layers, 60 micron gaps, long
pairs and triples, square stack): contact rank equals standard rank in every one. The old rule raised it in two of them
(318 against 164 with no offset; 207 against 175 with five slabs).

Which of the two changes does the work (parametrised copy of the rule; its default reproduces the built-in results):

| Rule variant | slabs 5,276: rank | bridge60 21,873: rank |
|---|---|---|
| old rule (no continuity, no veto) | 292 | 120 |
| continuity only | 292 | 151 |
| veto only | 151 | 120 |
| both (as committed) | 151 | 151 |

The veto is what fixes the slabs. The continuity test does not fix them by itself; it protects the synthetic
"crossings" unit test.

## New rank regression

`python scripts/benchmark_twod_asymmetric.py slabs4 compressed --check-contact-rank` passes: 151 and 151 at 5,276
unknowns. With the 8c9a8199 `_contact_order` substituted in memory (`scripts/regcheck_old.py`) it fails as intended:
151 against 292, "Contact raised the stacked slab inverse rank." The generator in the benchmark reproduces my
geometry (same unknown count and ranks as `gen.py slabs h=6e-4 count=4`).
Unit tests: 90 pass in default mode and with the variable set to `both`.

## Original near-contact benchmarks

Six cases, contact and both, against dense LU, 72 angles (`tables/accuracy_six_cases_contact_both.md`): every figure
is identical to the first review to the printed digit - ranks 97 (bridge60), 98 (bodies600), 229 (bridge600), 158
(tilted60), 69, 74; worst physical backward error 3.51e-13; worst field error 5.9e-11 (contact), 1.64e-11 (both).
Twelve robustness geometries in contact mode: identical to the first review except the four-slab case, which now
matches standard (rank 143, was 222).

## Unchanged standard behaviour

* Far fields at e379f735 and 8c9a8199 are bit-identical in standard, weighted and both modes (bridge60, bodies600).
  Standard was bit-identical to main in the first review; hmatrix.py changed only in where the mode is read.
* 1 and 2 threads: bit-identical.
* A misspelt mode with a dense solve now raises `ValueError` (L2 fixed).

## Large scale and memory forecasts (both mode)

| Case | Unknowns | inverse rank (first review) | peak MiB | forecast MiB |
|---|---|---|---|---|
| bridge60 | 10,993 | 107 (107) | 617 | 1,110 |
| bridge60 | 21,873 | 151 (120) | 1,258 | 2,307 |
| bridge60 | 30,579 | 200 (126) | 1,944 | 3,605 |
| bodies600 | 21,500 | 113 (113) | 1,671 | 2,231 |
| bodies100mm | 21,500 | 84 (84) | 1,422 | 2,219 |

The bridge still solves at 22k and 31k where standard fails, well inside its forecast. Peak memory moved by +0.4 % and
+2.5 %. On the slabs the forecast is exceeded by 9 % at 14k and 12.5 % at 28k in contact mode and by 9 % and 13 % in
standard mode: that is the pre-existing behaviour, now described in the documentation as a planning aid.

## Threshold sensitivity (corrected rule)

* Slabs at 5,276 unknowns: rank 151 for all 16 settings tried with the veto on (minimum cluster 512 to 2,048, reach
  0.5 to 10 %, fraction 2 to 12 %, continuity 5 to 40 reaches). The fix does not depend on tuning.
* bridge60: rank 97 for most settings; 120 with reach 0.5 % or minimum 1,024; 246 with minimum 2,048; 460 (rule off)
  with reach 10 % or continuity 40. bodies600: 98, or 287 (off) with reach 0.5 % or 10 %, fraction 12 %, continuity 40.
  bridge600: 229, or 102 with reach 5 %. tilted60: 158 throughout.
* The cliffs reported as M2 remain, and the continuity length is a new one, but all are on the benefit side: when the
  rule switches off the result is the standard ordering.

## Remaining, non-blocking

1. **Continuity length trims the deep-level benefit at scale (new, low to medium).** On bridge60 the rank is now 151 at
   22k and 200 at 31k (was 120 and 126); inverse storage +2 to 3 %. Half of the events on 1,367-unknown clusters are no
   longer accepted. With the continuity length at 5 or 3 reaches instead of 10 the 22k rank is 120 again, and the slab
   result is unchanged for 5 to 40 reaches. I did not check whether Codex's `test_crossings_are_not_extended_faces`
   still passes at 5. The rank is a factor of ten below the cap, so this is tuning, not a defect.
2. **Small operator cost on stacks (low).** The rule still fires on a few 660-unknown clusters in the slab stack.
   Operator storage rises 9 to 14 % at about 5k unknowns (322 to 352 MB) with the rank unchanged; inverse storage falls
   3 %. At 14k and 28k the net is a saving (inverse -9 % and -14 %).
3. **The rank regression is a script, not a unit test (low).** It takes a few minutes and is not part of the hosted
   test run; the three new unit tests cover the ordering logic on point sets only.
4. **Scope (documented).** The rule acts on axis-aligned gaps only; tilted60 is unchanged at rank 158.
5. **Audit criteria in the documentation (carried over, M3).** The field criterion of 1e-10 is failed by the standard
   mode itself on the 5,276-unknown slabs (1.66e-10) and on the curved near-contact case. It is a comparison at the
   noise floor, not a pass/fail property of a mode.
6. **Pre-existing, outside this PR:** run-to-run nondeterminism from random validation rows (seen again on the curved
   near-contact case: physical backward error 4.0e-12 and field 3.9e-10 in one run with an ordering identical to
   standard); sampled validation blind to an isolated wrong coefficient.

## Recommendation

* Merge PR #53 as opt-in; default stays `standard`.
* Adaptive weighting: unchanged since the first review; candidate for default after a Windows soak.
* Contact ordering: keep opt-in. H2 no longer stands in the way; before making it the default, settle item 1
  (continuity length) and run it across the regression set on Windows.

## Not checked

Windows and macOS execution; timings (shared machine); slabs beyond 28k; nested bodies; graded meshes; P2/P3 with
the rule firing; tiled backend in isolation. The automatic refinement and shared TE/TM assembly prototypes were not
reviewed.

## Reproduce

`NEW` and `OLD` are detached worktrees of e379f735 and 8c9a8199; 1 thread.

```
python scripts/gen.py slabs G/s4.geo h=2.2e-4 count=4          # 1.4e-3: 2,316  6e-4: 5,276  2.2e-4: 14,192  1.1e-4: 28,248
python scripts/hx.py NEW/tools/GHOST G/s4.geo 1 meters compressed out.json exp=standard step=30
python scripts/hx.py NEW/tools/GHOST G/s4.geo 1 meters compressed out.json exp=contact step=30
python scripts/hx.py OLD/tools/GHOST G/s4.geo 1 meters compressed out.json exp=contact step=30
(cd NEW/tools/GHOST && python scripts/benchmark_twod_asymmetric.py slabs4 compressed --check-contact-rank)
python scripts/regcheck_old.py NEW/tools/GHOST OLD/tools/GHOST/ghost_backend/linalg/hierarchical.py      # must fail
# rule variants: min cluster, reach, count, fraction, continuity in reaches (0 = off), veto (1/0)
python scripts/hx.py NEW/tools/GHOST G/bridge60_x5.geo 5 meters compressed out.json exp=contact contact=512,.02,64,.06,5,1 step=30
bash scripts/aud.sh "bridge60 bodies600 tilted60 bridge600 bodies100mm foil2" "contact both"
bash scripts/adv.sh ; bash scripts/big.sh ; bash scripts/sens2.sh
```

Raw results: `raw/*.json`; tables in `tables/`.
