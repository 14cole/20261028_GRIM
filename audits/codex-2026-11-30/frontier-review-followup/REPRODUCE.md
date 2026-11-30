# Reproduce the frontier-review follow-up

The evidence supports two kinds of checks. Recalculate the claims from the archived complex fields first. Use a second writable extraction for fresh solves so the original receipts, refusals and timing measurements remain available for comparison. Linux x86-64 and Python 3.12 were used. All angular comparisons use the stored TE and TM complex amplitudes, including their phase.

## Obtain and check the evidence

Run from a local clone of `14cole/20261028_GRIM`. The review branch is `codex/ghost-frontier-independent-followup-2026-11-30`. The published directory is `audits/codex-2026-11-30/frontier-review-followup/`. The commands use Git objects directly so there is no need to switch your working branch. Set RESEARCH to an empty, writable directory with enough space for the extracted data and fresh results.

```sh
export REPO="$(git rev-parse --show-toplevel)"
export REVIEW_BRANCH=codex/ghost-frontier-independent-followup-2026-11-30
export REVIEW_DIR=audits/codex-2026-11-30/frontier-review-followup
export RESEARCH="$(mktemp -d)"
git -C "$REPO" fetch origin "refs/heads/$REVIEW_BRANCH:refs/remotes/origin/$REVIEW_BRANCH"
git -C "$REPO" fetch origin refs/heads/claude/stoic-johnson-3i6k4f:refs/remotes/origin/claude/stoic-johnson-3i6k4f
git -C "$REPO" show "origin/$REVIEW_BRANCH:$REVIEW_DIR/EVIDENCE.zip" > "$RESEARCH/EVIDENCE.zip"
git -C "$REPO" show "origin/$REVIEW_BRANCH:$REVIEW_DIR/ARCHIVE.json" > "$RESEARCH/ARCHIVE.json"
cd "$RESEARCH"
sha256sum EVIDENCE.zip
cat ARCHIVE.json
unzip -qo EVIDENCE.zip -d "$RESEARCH"
sha256sum -c EVIDENCE-SHA256SUMS > checksum-verification.log
```

Compare the SHA-256 printed by the first checksum command with the digest in ARCHIVE.json. The last command checks each extracted payload before any script regenerates a file. If you already downloaded EVIDENCE.zip and ARCHIVE.json, place them in the chosen directory and start with the checksum commands.

## Exact comparison sources

The shipping code is main at `394f7826bd80e69c71cd0d749424bcf45331c0be`. Claude's surveyed code and fixtures are at `8cb6a604b8dcf0103d9c0bff31c65b4d801af88c`. The original Codex frontier experiments, direct-moment code and raw corner results are at `bbbccc068e1ccfda2e35becaa6731fa14bc26e18`. The present study branches from the subsequent methods-survey review `cb6d6dddb6f22b058a145c33f60636bb415cb2d4`. Depending on your extraction, some audit inputs may already be present. These commands populate the complete source layout expected by the drivers.

```sh
export GRIM_ROOT="$RESEARCH/main"
export CLAUDE_ROOT="$RESEARCH/claude"
export MAIN="$GRIM_ROOT"
export SURVEY="$CLAUDE_ROOT/audits/claude-2026-11-30/frontier-review"
export CLAUDE_REVIEW="$SURVEY"
export PREVIOUS_STUDY="$RESEARCH/previous-study"
export EARLIER_MULTIPOLE="$PREVIOUS_STUDY/multipole"
mkdir -p "$GRIM_ROOT" "$CLAUDE_ROOT" "$PREVIOUS_STUDY"
git -C "$REPO" archive 394f7826bd80e69c71cd0d749424bcf45331c0be tools GRIM_Backend requirements.txt airfoil.geo | tar -xf - -C "$GRIM_ROOT"
git -C "$REPO" archive 8cb6a604b8dcf0103d9c0bff31c65b4d801af88c \
  audits/claude-2026-11-30/frontier-review audits/claude-2026-11-30/methods-survey \
  audits/claude-2026-11-30/precision-review audits/claude-2026-11-29/discretization-study | tar -xf - -C "$CLAUDE_ROOT"
git -C "$REPO" show bbbccc068e1ccfda2e35becaa6731fa14bc26e18:audits/codex-2026-11-30/discretization-frontier/EVIDENCE.zip > "$PREVIOUS_STUDY/EVIDENCE.zip"
(cd "$PREVIOUS_STUDY" && unzip -qo EVIDENCE.zip && sha256sum -c EVIDENCE-SHA256SUMS > checksum-verification.log)
```

The new archive includes this review’s raw fields and receipts and the four original Claude study directories used here, with tracked Python bytecode omitted. The earlier 3,130-file Codex archive remains a separate, digest-checked dependency for rerunning the old Galerkin map code and replaying its stored fields. The intended clone contains the objects named above. If using a shallow or partial clone, fetch the exact commits needed by the failed export or use a full clone. The previous ZIP SHA-256 is `0e9e6c464d9ca7eee2c7049268c9c58128b482c9c4686f2cb0c4c1e309ea3519`.

## Python environments

Use the release requirements for GHOST and a separate environment for the conforming finite-element experiment. Its research pins use different NumPy and SciPy versions. The shell activation commands below assume a POSIX shell.

```sh
python3.12 -m venv "$RESEARCH/venv-ghost"
"$RESEARCH/venv-ghost/bin/python" -m pip install -r "$GRIM_ROOT/requirements.txt"
python3.12 -m venv "$RESEARCH/venv-fem"
"$RESEARCH/venv-fem/bin/python" -m pip install -r "$RESEARCH/volume/requirements-research.txt"
. "$RESEARCH/venv-ghost/bin/activate"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export BENCH_CPU="$(python -c 'import os; print(min(os.sched_getaffinity(0)))')"
```

The FEM/DtN environment uses scikit-fem 11.0.0, Triangle 20250106, Shapely 2.1.2, NumPy 2.3.5, SciPy 1.17.0 and psutil. The release requirements pin NumPy 2.4.6 and SciPy 1.17.1. Native GHOST runs require the Linux libraries in the exported GHOST tree. Independent NumPy/SciPy solvers use their own operators. Run timing comparisons one at a time on the same machine and record CPU affinity, thread counts and concurrent work.

## Score the archived evidence

At the extraction root start with `python verify_review.py`. Each of these commands reads existing fields; several also rewrite summary JSON locally.

```sh
cd "$RESEARCH"
python verify_review.py
(cd replay && python score.py "$SURVEY" --prior "$PREVIOUS_STUDY" && python verify_cluster.py "$SURVEY" "$GRIM_ROOT" --score && python verify.py)
(cd mapladder && python score.py "$CLAUDE_ROOT" && python near_score.py "$CLAUDE_ROOT")
(cd twin && python score.py)
(cd connected && python geometry_guard.py && python score.py)
(cd volume && "$RESEARCH/venv-fem/bin/python" score.py)
(cd repeats && python six_metrics.py && python score.py && python verify.py)
(cd nearref && python score.py)
(cd airfoil_native && python score.py --fem-results "$RESEARCH/volume/results")
```

## Run the seven investigations and actual airfoil

Execute the following from the extracted root. Forcing fresh results on a new working copy matters for any driver that skips completed jobs. For example, in that second copy move the existing `connected/results`, `volume/results` or `repeats/results` directory aside before running that study, then create an empty directory under the same name. Keep archived reference folders and exact input files. See the individual reports for the differences between wall time, CPU time, sampled process-tree RSS and peak worker RSS.

1. **Survey replays and independent cluster references.** In `replay/`, run `python fresh_jobs.py "$SURVEY" "$GRIM_ROOT"`, `python identity_jobs.py "$SURVEY" "$EARLIER_MULTIPOLE" "$GRIM_ROOT"`, `python mode.py "$SURVEY/inputs/held.geo"`, and `python verify_cluster.py "$SURVEY" "$GRIM_ROOT"`. The last command generates the independent GHOST quadratic and cubic reference ladders. Run the replay scoring commands above to compare with Claude's archive. [Replay report](replay/REVIEW.md)
2. **New separated-body ladder.** In `mapladder/`, run `python run.py "$CLAUDE_ROOT" "$GRIM_ROOT"`, `sh native.sh "$CLAUDE_ROOT" "$GRIM_ROOT"`, and `python integrity.py "$CLAUDE_ROOT" "$GRIM_ROOT"`. Then run `python near_extension.py "$CLAUDE_ROOT" "$GRIM_ROOT"` and the two score commands above. The extended angular cap on the near pair was additional research after the frozen ladder refused. [Ladder and per-target costs](mapladder/REVIEW.md)
3. **Twin controller and actual face meshes.** In `twin/`, run `sh reproduce.sh`. It reconstructs the controller, compares literal file inputs with the generated mesh, reruns gap interventions and builds independent references. The driver uses GRIM_ROOT and SURVEY above; RESEARCH_PYTHON optionally selects your release interpreter. [Twin report](twin/REVIEW.md)
4. **Connected boundary-integral prototype.** In `connected/`, run `sh run.sh`, `sh run_controls.sh`, `sh run_additional.sh`, `sh robin.sh`, and `python geometry_guard.py`. Keep the original held, square, twin and junction literal geometry. Run `python score.py` with sibling twin and volume reference outputs available for cross-comparisons. [Connected solver](connected/REVIEW.md)
5. **Conforming FEM with an outgoing-wave exterior matched on a polygon.** In `volume/`, activate the FEM environment, run `sh run.sh`, `sh reproduce_extra.sh`, and `python time_tree.py` for the two-resolution held/twin full-job timings. Run `sh reproduce_airfoil.sh` to reproduce the separate bounded airfoil ladder, then `python score.py`. The airfoil uses its actual units in inches. Its 180 monostatic views run from −90° to +89° at 1° spacing; the other principal tests use 0–358° at 2° spacing. Reactivate the GHOST environment before the native commands.
6. **Repeating and distinct 20-body arrays.** In `repeats/`, use the entire command block in its reproduction guide, including the reference ladder, controlled retries, no-reuse ablation and six-metric check. `PYTHON=python sh cost_series.sh` alone regenerates the principal measured cost trials. The guide's supplemental series and scoring commands reproduce the additional results. Set BENCH_CPU to an allowed, otherwise unoccupied CPU. [20-body reproduction commands](repeats/REPRODUCE.md)
7. **Graded dielectric/conductor near-pair reference.** In `nearref/`, run `sh run.sh`, `python trace.py 6 6 32`, `python trace.py 8 10 40`, `python trace.py 10 13 48`, and `python replay_maps.py "$GRIM_ROOT" "$EARLIER_MULTIPOLE"`. The selected replacement field is `results/p3-n14-d13-r0.55-f6e-08/fields.npz`. Its distributed copy is `near-pair-5GHz-graded-reference.npz`; run `python score.py` to re-evaluate the original direct-moment arrays against it. [Reference details](nearref/REVIEW.md)

The shipped geometry inventory can be reproduced with the Python standard library and Git. From the repeats directory, run `python stock_inventory.py "$REPO"`. It reads the tracked geometry blobs on main at the precise commit above. [File-by-file counts](repeats/STOCK_INVENTORY.md)

**Independent native recheck on the distributed airfoil.** The `airfoil_native/` sequence plus the `volume/` sequence are the two independent numerical paths on the same geometry. Run the native sequence as follows with the release Python environment active. Successful computed fields and bounded refusals are both evidence. Retain the full angle array and the release .grim exports when scoring.

```sh
cd "$RESEARCH/airfoil_native"
mkdir -p results
taskset -c "$BENCH_CPU" python bounded.py results/5-c5 python native.py "$GRIM_ROOT" inputs/airfoil.geo 5 5 3 compressed results/5-c5
taskset -c "$BENCH_CPU" python bounded.py results/15-c6 python native.py "$GRIM_ROOT" inputs/airfoil.geo 15 6 3 compressed results/15-c6 --rhs auto
python score.py --fem-results "$RESEARCH/volume/results"
```

The worker monitors and numerical budgets are part of these particular experiments. Check the per-job records before equating a refusal with a completed field. The reported actual-airfoil differences are cross-solver or refinement comparisons; an exact far field is unavailable. Windows and a physical 32 GB desktop were outside this review.
