# Reproduce the transmission and placement review

The archive contains the source, literal fixtures, completed and refused worker receipts, phase-preserving complex fields and numerical references for this review. It also includes the five original Claude study directories used by the scripts and both copies of the independent volume solver. Use the original archived fields for a quick numerical replay. For fresh measurements use a second writable extraction so the original timings, refusals and reference arrays are available for comparison. The experiments used Linux x86-64 and CPython 3.12.

## Obtain and verify the payload

From a local clone of `14cole/20261028_GRIM` with its GitHub remote named `origin`, these commands read the published branch without changing the checked-out branch. A ZIP and ARCHIVE.json downloaded directly from the same commit also work.

```bash
export REPO="$(git rev-parse --show-toplevel)"
export AUDIT_BRANCH=codex/ghost-transmission-placement-review-2026-12-01
export AUDIT_DIR=audits/codex-2026-12-01/transmission-placement-review
export RESEARCH="$(mktemp -d)"
git -C "$REPO" fetch origin "refs/heads/$AUDIT_BRANCH:refs/remotes/origin/$AUDIT_BRANCH"
git -C "$REPO" show "origin/$AUDIT_BRANCH:$AUDIT_DIR/EVIDENCE.zip" > "$RESEARCH/EVIDENCE.zip"
git -C "$REPO" show "origin/$AUDIT_BRANCH:$AUDIT_DIR/ARCHIVE.json" > "$RESEARCH/ARCHIVE.json"
cd "$RESEARCH"
python - <<'PY'
import hashlib,json
from pathlib import Path
digest=hashlib.sha256(Path('EVIDENCE.zip').read_bytes()).hexdigest()
record=json.loads(Path('ARCHIVE.json').read_text())
assert digest in record.values(), (digest, record)
print(digest)
PY
unzip -q EVIDENCE.zip
sha256sum -c EVIDENCE-SHA256SUMS > checksum-verification.log
```

The bundled `claude/audits/` layout keeps the original audit dependencies together. Claude's source is `8a05f68161065603f39347225698b1e2a76bbffc`, with its plan at `523664480463a8217b65c47e8e9382179a267b31`. The reviewed methods-survey research was `cb6d6dddb6f22b058a145c33f60636bb415cb2d4`. Running the independent scorers does not require downloading the older Codex evidence ZIP. The following paths refer to the extraction, including for the two portable higher-order FEM implementations.

```bash
export SURVEY="$RESEARCH/claude/audits/claude-2026-11-30/survey-rebuttal"
export REBUTTAL="$SURVEY" CLAUDE_REVIEW="$SURVEY" CLAUDE_SURVEY="$SURVEY"
export VOLUME="$RESEARCH/p3/volume_source"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
```

## Rescore archived fields

These commands read saved arrays; several regenerate summary JSON in the working copy. Run them before moving any results directories. A Python environment with NumPy suffices for the raw field comparisons below. The release environment described next is also suitable. The oblique witness compares the complete 180-angle outputs against independently produced reference fields. Compute-heavy quadrature, mesh generation and fresh scattering solves are separate steps.

```bash
cd "$RESEARCH"
python verify_review.py
(cd replay && python rescore.py "$SURVEY" rescored.json && python core_score.py)
(cd mode && python score.py "$SURVEY")
(cd guard && python score.py)
(cd oblique && python score.py && python score_variants.py && python witness.py && python verify.py)
(cd occluded && python score.py && python verify.py)
(cd p3 && python score.py)
(cd prototype_cost && python score.py "$SURVEY")
```

The stock-airfoil study records mesh counts, estimates and predicted admission rather than computed far fields on large meshes. Its original counts and equivalence checks are stored in `stockmesh/results/`. [Stock preflight](stockmesh/REVIEW.md)

## Set up fresh solves

Use an external export of the unchanged shipping main at `394f7826bd80e69c71cd0d749424bcf45331c0be`, including the tracked native Linux libraries. If the object is absent from a shallow clone, fetch main or the named commit before exporting. The release and FEM studies used different NumPy/SciPy versions. These separate Python environments keep the comparison reproducible.

```bash
export GRIM_ROOT="$RESEARCH/main"
mkdir -p "$GRIM_ROOT"
git -C "$REPO" archive 394f7826bd80e69c71cd0d749424bcf45331c0be tools GRIM_Backend requirements.txt airfoil.geo | tar -xf - -C "$GRIM_ROOT"
python3.12 -m venv "$RESEARCH/venv-ghost"
python3.12 -m venv "$RESEARCH/venv-fem"
export PYTHON="$RESEARCH/venv-ghost/bin/python"
export FEMPY="$RESEARCH/venv-fem/bin/python"
export FEM_PYTHON="$FEMPY" FEMPATH=""
"$PYTHON" -m pip install -r "$GRIM_ROOT/requirements.txt" psutil
"$FEMPY" -m pip install -r "$VOLUME/requirements-research.txt"
. "$RESEARCH/venv-ghost/bin/activate"
export BENCH_CPU="$(python -c 'import os; print(min(os.sched_getaffinity(0)))')"
```

The release requirements pin NumPy 2.4.6, SciPy 1.17.1 and mpmath 1.4.1. The volume requirements specify NumPy 2.3.5, SciPy 1.17.0, scikit-fem 11.0.0, Triangle 20250106 and Shapely 2.1.2. The local volume copies originate in the frontier research at `372d59b2be8658bdf52db0099c3f0f5bc51a52df`. The original oblique, occluded and guarded geometries use metres. The stock airfoil GEO uses inches. Keep the per-study conversions and orientation conventions.

## Rerun the experiments

Run from a second extraction with the environment variables pointing to that copy. Set BENCH_CPU to an allowed, otherwise free CPU. To request fresh work from a resumable driver, move its completed receipts and corresponding fields into a separate directory in the working copy. Create empty output directories as needed. Keep archived references and controls required by that driver's scorer. Some checks expect specific reference filenames. The per-study guides explain those cases. Time each comparison sequentially when measuring speed.

1. **Claude raw field replay and the interior conductor mode.** From `replay/` run `taskset -c "$BENCH_CPU" sh guard_jobs.sh` in the release environment. The independent volume control uses the FEM interpreter. Run `PATH="$(dirname "$FEMPY"):$PATH" taskset -c "$BENCH_CPU" sh rerun_volume.sh`, then `python core_score.py`. Preserve the supplied `core.geo`; the solver commands use it directly. [Replay and core resonance](replay/REVIEW.md)

2. **Boundary-flux control at the oblique air mode.** From `mode/` run `python run.py "$SURVEY" --cpu "$BENCH_CPU"`, `python score.py "$SURVEY"` and `"$FEMPY" eigen.py`. Flux and direct jobs use the same nodes in the intermediate rung. The independent eigenfrequency test solves a homogeneous two-dimensional interior problem. [Mode checks](mode/REVIEW.md)

3. **Shipping Automatic near the 1e−3 boundary.** From `oblique/` run `taskset -c "$BENCH_CPU" sh run.sh`. It consumes REBUTTAL, GRIM_ROOT, VOLUME, FEMPY and FEMPATH defined above. Run the independent flux controls before scoring cross-comparisons that use `../mode/results/`. Then use `python witness.py` and `python verify.py` to check the unmodified 19- and 20-PPW submissions. [Oblique regression witness](oblique/REVIEW.md)

4. **Thin-gap refusal, arithmetic correction and independent block reference.** The guard report provides the exact stock, compensated, native and Python-kernel commands. The fast regression reads the captured failing pair and the independent high-precision reference already present in `guard/results/`. Full fresh comparisons write to separate output prefixes. The refusal on stock is an expected reproduction outcome. The independent check in `patchcheck/check.py` is for a disposable patched main tree. With `guard/compensated-frame.patch` applied there as described in the guard report, run `GRIM_ROOT=/path/to/disposable-patched-export python patchcheck/check.py` from the evidence root. Leave the main export used by the other studies intact. [Root cause and candidate checks](guard/REVIEW.md)

5. **Occluded tip, actual blocked and open controls.** In `occluded/` run `python fixtures.py`, `sh run.sh`, `sh reproduce_extra.sh`, `sh cost.sh`, `python score.py` and `python verify.py`. The driver uses PYTHON for native/multi jobs and FEM_PYTHON for the independent volume controls. This test stores intermediate placement decisions as well as emitted fields. [Occlusion evidence](occluded/REVIEW.md)

6. **Two new rule-mesh versus uniform P3 comparisons.** In `p3/`, start with `mkdir -p inputs results`. Generate inputs and run the original shipping cases with `taskset -c "$BENCH_CPU" python run.py`. Run `bash strict.sh`, `bash ablate.sh` and `bash comparable.sh` in the release environment. The comparable series is intended for an empty set of priced receipts; earlier repetitions in the extraction are for raw replay. Run `python multi_job.py step` and `python multi_job.py slot` for the original multi ladder on the two withheld bodies. Generate the independent reference ladder with `PATH="$(dirname "$FEMPY"):$PATH" taskset -c "$BENCH_CPU" bash volume_run.sh`, then `python score.py`. Bash is needed by drivers using here strings. The per-run meshes and fields remain under `p3/results/`. [Withheld-body rule-mesh study](p3/REVIEW.md)

7. **Prototype cost attribution and stock mesh preflight.** In `prototype_cost/` run `taskset -c "$BENCH_CPU" python run.py "$SURVEY"`, then `python score.py "$SURVEY"`. In `stockmesh/` run `taskset -c "$BENCH_CPU" sh run.sh`. The former includes the original guard and publication decisions. The latter only constructs and analyzes mesh counts. [Diagnostic costs](prototype_cost/REVIEW.md) · [Airfoil geometry counts](stockmesh/REVIEW.md)

8. **Compare arithmetic on every thin-gap pair.** The frame-scope study uses the original main checkout for all three trial modes and changes evaluation only inside its fresh processes. Use its exact pair and alternating ordinary-job commands and receipts. [All-pair frame control](frame_scope/REPORT.md)

For Claude’s original Part A and B jobs, run the handoff’s `run_a.sh` and `run_b.sh` from the original survey directory in a separate working copy. Those scripts use the bundled sibling studies, including the earlier layer kernel under discretization-study/vendor. Their resume logic uses existing receipts; retain the original arrays for reference and use fresh results directories to recompute the jobs. See Claude’s REPORT for the separate cross-junction witness. All of its raw arrays used by this review are already in the evidence archive. Single-host Linux results measure these implementations, fixtures and policies. Windows and a physical 32 GB desktop were outside this review.
