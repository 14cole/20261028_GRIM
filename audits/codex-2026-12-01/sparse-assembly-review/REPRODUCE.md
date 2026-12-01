# Reproduce the Compressed assembly review

The evidence ZIP includes literal geometries, reconstruction scripts, solver receipts, per-angle complex fields, and Claude’s sparse-assembly sources and raw results with the older imports in their original directory layout. The numerical baseline is GHOST main `394f7826bd80e69c71cd0d749424bcf45331c0be`. Claude’s study is `d633b9eae3a09127efda728d62b6069225bb7f20`, its plan is `e330ee3b580dbcac8fa404e4f1169b3d7eb80103`, and the prior general-geometry study is `33e30a537f60c2656e8a6c4efcb8d5c52616eeaa`.

## Retrieve and verify the evidence

Run in a clone of `14cole/20261028_GRIM` with its GitHub remote named `origin`. The following reads the branch without switching your current checkout. The report and archive can also be downloaded directly from the same commit.

```bash
export REPO="$(git rev-parse --show-toplevel)"
export RESEARCH_BRANCH=codex/ghost-sparse-assembly-review-2026-12-01
export RESEARCH_DIR=audits/codex-2026-12-01/sparse-assembly-review
export AUDIT="$(mktemp -d)"
git -C "$REPO" fetch origin "refs/heads/$RESEARCH_BRANCH:refs/remotes/origin/$RESEARCH_BRANCH"
git -C "$REPO" show "origin/$RESEARCH_BRANCH:$RESEARCH_DIR/EVIDENCE.zip" > "$AUDIT/EVIDENCE.zip"
git -C "$REPO" show "origin/$RESEARCH_BRANCH:$RESEARCH_DIR/ARCHIVE.json" > "$AUDIT/ARCHIVE.json"
cd "$AUDIT"
python - <<'PY'
import hashlib, json
from pathlib import Path
digest=hashlib.sha256(Path('EVIDENCE.zip').read_bytes()).hexdigest()
assert digest in json.loads(Path('ARCHIVE.json').read_text()).values(), digest
print(digest)
PY
unzip -q EVIDENCE.zip
sha256sum -c SHA256SUMS.txt > checksum-verification.log
export SPARSE="$AUDIT/claude/audits/claude-2026-12-01/sparse-assembly"
export SPARSE_STUDY="$SPARSE" CLAUDE_STUDY="$SPARSE" CLAUDE_SPARSE="$SPARSE"
```

## Replay the saved results

Start with the NumPy-only top-level verifier. These checks read the archived fields and generation receipts. They require no shipping checkout or compiled integrations. The original Claude output arrays store TE/TM in the fixed angle order specified by `job.py`: 0–358° in 2° increments. The field score divides the maximum absolute complex difference by the reference peak independently in each polarization. This retains the phase information.

```bash
cd "$AUDIT"
python verify.py
(cd replay && python replay.py "$SPARSE" /tmp/ghost-sparse-archive-replay.json)
(cd nativecount && python score.py "$SPARSE")
(cd fault && python score.py)
(cd tolerance && python score.py)
(cd policy && python levels.py "$SPARSE" && python witness.py && python summarize.py && python margin.py)
(cd pricing && python score.py --results results --claude "$SPARSE" --output /tmp/ghost-sparse-pricing-summary.json)
```

Some component scorers rewrite their summary JSON. Use a working copy for those checks. Keep one pristine extraction to verify later against its checksum manifest.

## Prepare the fresh-run environments

Use a separate writable extraction for fresh jobs, with `AUDIT` and the four sparse-study environment variables pointing to that copy. Create two Python environments. The release measurements use the shipped Python bindings, native Linux shared libraries and release dependencies. The independent finite-element references use a separate numerical stack. The examples assume Linux, CPython 3.12, Bash, taskset, and a C compiler for the optional C-loop control.

```bash
export GRIM_ROOT="$AUDIT/main"
mkdir -p "$GRIM_ROOT"
git -C "$REPO" archive 394f7826bd80e69c71cd0d749424bcf45331c0be tools GRIM_Backend requirements.txt | tar -xf - -C "$GRIM_ROOT"
python3.12 -m venv "$AUDIT/venv-release"
python3.12 -m venv "$AUDIT/venv-fem"
export PYTHON="$AUDIT/venv-release/bin/python" FEM_PYTHON="$AUDIT/venv-fem/bin/python"
"$PYTHON" -m pip install -r "$GRIM_ROOT/requirements.txt"
"$FEM_PYTHON" -m pip install -r "$AUDIT/fault/volume_source/requirements-research.txt"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NESTED_G_ANC=256 NESTED_DELTA=0.05
export BENCH_CPU="$("$PYTHON" -c 'import os; print(min(os.sched_getaffinity(0)))')"
```

Fetch the pinned main commit if the shipping object is absent from a shallow clone. The release requirements include NumPy 2.4.6 and SciPy 1.17.1. The FEM volume references use NumPy 2.3.5, SciPy 1.17.0, scikit-fem 11.0.0, Triangle 20250106 and Shapely 2.1.2, with their sources and requirement files under `fault/volume_source` and `tolerance/volume`. Numerical references come from solving the same constitutive and boundary problem at higher spatial resolution. A same-mesh Dense comparison addresses algebraic differences. Inter-code mesh-refinement spread is relevant to a claim about physical field accuracy.

## Run individual studies

The defaults below reproduce the original fixture, decisions and reference inputs. Move archived `results/` directories aside and recreate empty ones in the fresh extraction for studies whose drivers skip completed receipts. Preserve the separate `claude/` tree and use a new writable destination for re-running Claude’s own scripts. Keep the original archive intact. Fresh timing comparisons should run sequentially on an otherwise free CPU. Timings from different experiments differ in thread count, host scheduling, instrumentation and whether the driver counts the entire process tree. Compare within a matched campaign.

| Directory | Fresh run or verification |
|---|---|
| `replay/` | `"$PYTHON" replay.py "$SPARSE" replay.json` rescans the supplied original evidence, including all field columns and complete-job receipts. |
| `nativecount/` | `"$PYTHON" check_c.py`, `bash run.sh`, then `"$PYTHON" score.py "$SPARSE"`. The first check compiles a temporary instrumented copy of release far.c. The complete comparisons use the unmodified shipped library. |
| `automatic/` | Create `results/`. Run `taskset -c "$BENCH_CPU" bash series.sh` for shipping, nested and Dense with the original Automatic policy. The two hierarchical runs include expensive complete-list validation at each selected mesh. Once `nested-operators.json` is available in `results/`, run `taskset -c "$BENCH_CPU" "$PYTHON" run.py nested substitute substitute` to replay the diagnostic that replaces previously identified lists by exact coefficients. This is a retrospective intervention. |
| `oracle/` | Run `"$PYTHON" check.py --ghz 2.5 --ppw 8 --out check` and `"$PYTHON" check.py --ghz 0.9 --ppw 8 --out low` for independently assembled Dense vs reordered regional coefficient requests. The geometry and block controls use `automatic/results/nested-operators.json` and the corresponding row profiles. Run `"$PYTHON" target.py 2 9 432 --geometry-only` and `"$PYTHON" target.py 3 9 653 --geometry-only`. Removing `--geometry-only` also builds Dense reference coefficients and checks the same lists under independent query shapes. |
| `policy/` | Create `results/`. Run `taskset -c "$BENCH_CPU" bash run.sh nested mixed 12 shipping mixed 12 nested mixed 24 shipping mixed 24` for physical held-out-column and verification work. Use the four raw-replay commands above afterward. |
| `fault/` | `"$PYTHON" regression.py` runs the short operator-contract regression. `bash run.sh` runs isolated faults, baseline Compressed, Dense and native P3 references. `bash reference.sh` generates the two independent FEM references. Finish with `"$PYTHON" score.py`. These jobs include exact diagnostic probes. |
| `tolerance/` | `bash run.sh` runs the smaller fixed/Automatic tolerance jobs and fixed native reference jobs. `taskset -c "$BENCH_CPU" "$PYTHON" extra.py --large` runs the higher-density extension. `taskset -c "$BENCH_CPU" bash volume.sh` produces the separate FEM fields with FEM_PYTHON. Finish with `"$PYTHON" score.py`. |
| `large/` | Create `results/`. Run `taskset -c "$BENCH_CPU" bash series.sh` for complete fixed-P1 jobs on the 13,938-unknown original mixed body. Then run `taskset -c "$BENCH_CPU" bash audit.sh` for the separate all-entry checks. The first driver uses Claude’s fresh-process monitor. The second exhaustively verifies the stored operator and records measured sample-gate refusals. |
| `pricing/` | Run `"$PYTHON" run.py --cpu "$BENCH_CPU" --output results`, then `"$PYTHON" score.py --results results --claude "$SPARSE" --output summary.json`. The release solver is identical across compared runs. The experiment separately prices Claude’s research instrumentation. |

For the original four-thread sparse-assembly campaign, use a separate copy of `$SPARSE` in its existing sibling tree layout and run `bash run_all.sh` and `"$PYTHON" score.py` there, with the release virtual environment on PATH. The original script resumes completed jobs and expects its output directory to exist. Exhaustive and fault-injection jobs are distinct from clean complete-job timing. A Python wrapper’s displayed geometry-support count cannot establish how many true wavenumber-specific native integrations or repeated Gauss evaluations took place.

All recorded fresh jobs used Linux containers. Windows execution, multiple desktop architectures and a physical 32 GB machine were outside this study.

For the stock-airfoil tolerance transfer check, run `bash foil.sh` from `large/`, then `python score.py`. [Separate storage comparison](storage/REVIEW.md)
