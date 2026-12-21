# Reproduce the native P1 transfer study

[Results](README.md) · [Score script](score.py) · [Program scorecard](https://github.com/14cole/20261028_GRIM/blob/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/validation/SCORECARD.md)

## Offline

From this evidence root in a clean checkout, first check the inventory. The scorer and tests are standard-library only. Work in a fresh scratch copy, preserve any earlier results and do not run Python with assertions disabled.

```bash
set -euo pipefail
sha256sum -c --quiet SHA256SUMS
EVIDENCE=$PWD
S=$(mktemp -d)
mkdir "$S/check"
cp *.gz *.py *-series.json "$S/check/"
cd "$S/check"
python3 -B test_score.py
python3 -B score.py
python3 -B verify_aux.py
for item in cases.csv audits.csv scores.json profiles.csv; do cmp "$item" "$EVIDENCE/$item"; done
```

## Sources

Use a local Linux git checkout with the named commits. Read the scripts and patch before running anything. No network, queue executor, installed service, user settings, Windows machine or product checkout is needed for the actual experiment. For git archives use the tool subtree of main, the complete native kit and the portfolio subdirectory. All must be available locally. S must be a new directory on a writable volume supporting shared libraries and enough temporary storage. The actual research build used an executable, memory-backed temporary volume. P denotes the absolute path to an existing Python with the GHOST dependencies. Reference host used Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2.0, Linux x86-64, Intel Xeon Platinum 8573C, cgroup limit 16 GiB and a four CPU quota.

```bash
: "${REPO:?}" "${P:?}" "${S:?}" "${EVIDENCE:?}"
export R="$S/build" KIT="$S/native-kit" PANEL="$S/panel" TMPDIR="$S/tmp"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
mkdir "$R" "$KIT" "$PANEL" "$S/results" "$TMPDIR"
mkdir "$R/base" "$R/check"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar xf - -C "$R/base"
git -C "$REPO" archive 75cf508037fb066acd70e484462b5127968b49d8 | tar xf - -C "$KIT"
git -C "$REPO" archive c0cee53da8b379a958a57bd0451ef3f9142f2ddd:orchestration/tools/portfolio | tar xf - -C "$PANEL"
echo "f99bd39ff1f7e612202c07bb5fd705630ea3c93eba9ccfbe142977d6cefdfa85  $KIT/native-p1.patch" | sha256sum -c -
cp -R "$R/base" "$R/trial"
(cd "$R/trial" && git apply -p3 --whitespace=nowarn "$KIT/native-p1.patch")
"$P" -IB "$KIT/src/compile.py" "$R/trial"
near=ghost_backend/twod/assembly/native/libghost_near.so
sha256sum "$R/base/$near" "$R/trial/$near"
cp -R "$R/trial" "$R/legacy"
cp "$R/base/$near" "$R/legacy/$near"
cp "$EVIDENCE"/{one,run,proof,cases,audit}.py "$R/check/"
cat "$EVIDENCE/supplement.py" >> "$R/check/cases.py"
cd "$S/results"
export PYTHONPATH="$PANEL:$EVIDENCE"
"$P" -B "$EVIDENCE/history.py" "$KIT"
```

Expected near library SHA-256 on this host was `38445ddcea6ad61bf5650aab851021f2048347e38ddef05eef54f2f03917b2ba` on main and `04b8c1ab85a8538f61677c0ea704a8d3f15137888c3d3dbfc500b34b8c796990` on the candidate. New compiler or hardware results must be reported separately. The research patch lacks release manifests. No binary is included here.

## Solver measurements

The time panel in [run.py](run.py) launches one separate process per solve pinned to its own CPU in each of four lanes. Within a lane pairs always run consecutively. Starting arm is balanced by lane, case and repetition. Do not run this schedule on a host with insufficient space or CPU affinity. The native executable dependencies and taskset must already work. The four-thread large reference command currently assumes CPU IDs 0–3. A different CPU set requires changing that affinity and reporting the difference. Use these commands in a clean scratch directory, never in a live benchmark.

```bash
"$P" -B "$EVIDENCE/run.py" main
for i in 0 1 2 3 4; do "$P" -B "$R/check/proof.py" "$i"; done
"$P" -B "$EVIDENCE/score.py"
"$P" -B "$EVIDENCE/test_score.py"
for arm in base trial; do taskset -c 0 "$P" -B "$EVIDENCE/physical.py" "$R/$arm" "$arm-series.json"; done
taskset -c 0 "$P" -B "$EVIDENCE/attribute.py" "$R/trial" profiles.gz notch10 magnet10 prism loose
for k in insert backed; do taskset -c 0 "$P" -B "$EVIDENCE/diagnose.py" "$k"; done
for k in prism loose notch10 magnet10; do taskset -c 0 "$P" -B "$EVIDENCE/overlap.py" "$R/trial" "$k"; done
for k in ramp loose; do
    for arm in base trial; do taskset -c 0 "$P" -B "$EVIDENCE/notices.py" "$R/$arm" "$k" "$arm"; done
done
"$P" -B "$EVIDENCE/verify_aux.py"
```

The recipe intentionally serializes the untimed follow-ups to simplify admission. In the original run, as each main lane finished the corresponding control group could use its freed CPU. Group 0 contains the three additional timed controls before the numerical checks. Groups 1 and 2 waited for the 8,624-unknown dense pairs to finish. Group 3 waited for one of groups 1 and 2 to finish. The largest direct reference ran after all four groups. Physics and profiling used the freed first lane. A short older-library smoke check also overlapped part of round two of the large timings. Within-host resource sharing and timing drift are limitations. Reproduce the direction and spread with new pairs. Never compare individual seconds across hosts or combine concurrent throughput with isolated timings.

- One run per process, fresh angular basis, automatic factorization with fixed global P1 or P2 mesh, automatic RHS compression, 256+105 columns per polarization, strict gates, one assembly and BLAS thread per timed run. Mirror LU disabled throughout. Cases, geometry multipliers, frequencies and budgets are in [cases.py](cases.py) and [supplement.py](supplement.py). The latter preserves identical geometry when budgets change.
- The harness replaces only the H-matrix module's source of random validation-row seeds in the isolated child. It supplies 4100500 plus 100 times round plus validation draw index. Actual sampling and verification remain enabled. Fit parameters are those of main. Panel and corner inputs are unchanged within pairs. All solver hooks are in memory. Trial calls count nonempty returns from the native functions. Both arms fingerprint the actual mesh inside the timed interval. Cold time includes fresh interpreter, taskset, imports, checking and result serialization. Peak is single-process maximum RSS from Linux getrusage before serializing results, in MiB.
- [audit.py](audit.py) records original RHS and solutions, then directly evaluates the delivered columns with a newly assembled main dense matrix and direct RHS. Full arrays live only in the comparison directory, never in the evidence. Larger cases use the matched candidate capture given exact equality of all returned field digests, numerical work and dispatch between main and candidate. For the two rich controls the larger budget enables dense as another possible backend. It does not force the selection. The separate reference always forces dense, uses in-memory residual storage, and retains admission. Its cap is separate from the timing budget. All-row residuals use [the dense implementation](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/dense.py#L364-L385). The physical metric is the infinity-norm residual divided by the standard normwise denominator. The equilibrated metric uses the dense system condition scaling and 1-norm.
- A row in a .gz file is a separate gzip member containing one JSON line. Timing failures stay in the file and terminate repetitions for that case. Do not reuse an interrupted output path. Keep original bytes and restart in a new directory if needed. The verifier blocks a changed mesh, missing arm, inactive expected kernel or numerical drift. It records refusals and numerical misses separately. Condition limit 1e6, backward errors 1e−12, per-channel peak-normalized field target 1e−10. The supplementary dB and phase metrics use reference amplitudes at least 1e−4 of channel peak. Absolute complex error is reported below that level. Neither the ledger nor the harness adjusts solver gates.

## Untimed diagnostics

The diagnostics call the same solver on fresh copies in separate processes. The original auxiliary runs could overlap reference calculations or each other, never part of the speed score. The instrumented solver never reuses, bypasses or changes a coefficient. Timings and memory in these diagnostic files include instrumentation. Do not use them for performance comparisons.

- [diagnose.py](diagnose.py) captures reference RHS and each solution from main with hierarchical and dense factors, with automatic and direct angular solves. It checks mesh equality and identical excitation blocks. The residual split uses the same solution and scale for each term. Compare maxima separately, without adding them. The per-angle list records field misses, not residual misses.
- [notices.py](notices.py) replays the requests that reported warnings and checks the actual text on both builds. [verify_aux.py](verify_aux.py) also checks that the profile and interaction probes deliver the timed fields and ranks.
- [overlap.py](overlap.py) counts only successfully evaluated native far selections in one request. It keys each group by the complex wave number, rule, basis, requested flags, outputs and digests of the actual table arrays. Within that group it identifies each side by all quadrature coordinates and the normal in FP64. An ordered pair counts once per active mask entry. A repeated tile also requires identical axis lists in the same order and the identical mask. A bitmap union computes the distinct count, including duplicate selectors. Weighting by the square of the quadrature order counts point pairs. This is an unlimited reuse opportunity estimate within the recorded call stream. It excludes the fallback kernel, different orders, reciprocal swaps, cache traffic and lookup time. It does not demonstrate that storing or reusing any results saves time.
