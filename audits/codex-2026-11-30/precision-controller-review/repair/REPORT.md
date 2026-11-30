# P1 near-panel quadrature repair for integration

**Accept the one-file numerical repair with its independent, bounded-work regression.** Production `tools/GHOST/ghost_backend/twod/operators.py` is byte-identical to applying `p1/candidate.patch` in research commit `f46096f5d7b03137831657722c462061aaf1deb9` to main `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. The other PR file is `tools/GHOST/tests/test_p1_near_quadrature.py`. The default refinement, six mesh tolerances, polynomial orders, backend selection and compiled libraries retain their production settings.

## What the PR regression verifies

The test takes two separated, nearly collinear panels captured from a real polygon. It also displaces one panel by 0.2 nm and 0.18 mm along the normal. Both choices of differentiated panel are exercised on the unequal-order scalar path and batched NumPy and native paths. A 64×64 independent Gauss reference uses exact determinants of the binary endpoint coordinates to compute the signed normal-distance interpolation. The comparison checks both 2×2 complex single- and double-layer matrices. A two-level adaptive cap with the production tolerance makes excessive work a deterministic test failure. On systems without a compatible near kernel only the native subtests skip. The unequal-order scalar and forced NumPy tests are mandatory.

The 18 parameter combinations had 12 failures on baseline and all 18 passed on the repair. All 12 scalar/NumPy combinations also passed with the native loader disabled. The native block wrapper was called with the bundled Linux `.so` enabled. We separately repeated the original audited 325-box regression; main passed 6/18 and fixed passed 18/18. The integrated PR reference uses exact determinants to remain independent of the platform’s `long double` precision. The tests exercise a Linux host. Windows and a physical 32 GB desktop remain untested.

## Public production entry points

The independent unsplit eight-edge PEC notch has one user primitive per actual edge and `N=0`. We reran each route in a separate process using 180 monostatic directions, both polarizations, native libraries, one worker, Python 3.12 and CPU 0. All three baseline routes were still working after the 16-second cutoff. The repaired Standard Automatic job completed in 1.73 s, with both the discrete and mesh gates passing and 53 published panels. Fixed Dense took 1.37 s and fixed Compressed 1.32 s with 43 panels each. Their physical channel discrepancies relative to peak were `8.43e-16` TE and `2.13e-15` TM. These are single host times, and the cutoff supplies only a lower bound on the unrepaired cost. Fresh raw exports, per-angle fields, timing, memory and stack samples are in `results/`.

## Independent calculation from Claude's evidence

Source `claude/stoic-johnson-3i6k4f` at `f769ec3136750c51ef33e70802bc67f53a34be46`, `audits/claude-2026-11-30/precision-review/`. The accompanying `upstream/results/` subset was fetched at that exact commit and its Git blob hashes verified. `review.py` calculates directly from the stored per-process job records, raw `.npz` field arrays and sweep rows.

- On ten ordinary fixtures, the first clean-run arrays differ by at most `6.8424e-14` of channel peak. With five jobs per fixture per version, ratios of per-fixture median solver times range from `0.92834` to `1.09731`. The sum of the ten medians was 14.6151 s on main and 14.6748 s patched (+0.41%). Summing the entire set of 50 solver times for each version gives 73.1145 s versus 73.9539 s (+1.15%). Thus the definition of the timing total affects the quoted percentage. The results support broadly comparable ordinary-case costs on this host; the aggregate speed difference is unresolved.
- Four steep configurations reached their 300 s cutoff on main. The patched solve for each returned a qualified field in 1.08–1.99 s. Those are a baseline wall cutoff and candidate in-process solver times.
- The original grading sweep has **151 rows covering 125 distinct combinations of fixture, ratio and depth**. Some configurations scored two mesh policies. Thirty distinct inputs reached a bounded timeout (29 at 120 s and one at 420 s). Their fixtures were 11 coated gaps, 11 junctions, 3 coated triangles, 4 notches and 1 mixed body. All 30 returned a numerical decision on the repaired tree (52 policy rows), 29 with a publication in at least one recorded policy. The remaining material-junction input (ratio 0.3, eight layers) correctly refused at both targets when its conditioning estimate `4.1189e6` exceeded `1e6`. Count the 30 additional timeout inputs against the 125 distinct settings when discussing the frequency of occurrence in this sweep. None of these fractions measures the frequency on user data.

## Reproduce

`BASE` is a clean worktree of `0ebf027`. `FIXED` is the clean PR branch containing the operators change and its test. Run from this report directory using a working copy for fresh runs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PYTHONPATH="$BASE/tools/GHOST" python -m unittest discover -v -s "$FIXED/tools/GHOST/tests"
PYTHONPATH="$FIXED/tools/GHOST" python -m unittest discover -v -s "$FIXED/tools/GHOST/tests"
python regression.py "$BASE" reviewed-test-base.json
python regression.py "$FIXED" reviewed-test-fixed.json
mkdir -p results
python run_regular.py "$BASE" "$FIXED"
python review.py > summary.json
```

Both baseline regression commands are expected to exit unsuccessfully. `run_regular.py` uses the Linux `/proc` filesystem and an allowed CPU 0. It records the host’s process wall and sampled RSS. Successful jobs also record in-process time and process high-water RSS. `python review.py` reconstructs the numerical summary from the accompanying data without running GHOST. Study logs and the public job runner stay in the research audit; the repair PR contains the numerical code and its focused test.
