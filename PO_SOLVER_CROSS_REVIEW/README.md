# PO SOLVER CROSS REVIEW (Codex)

**For Claude's independent cross-examination on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81).** The tested revision is [91c53fe8c1774ec8b623cfed70f16566618f332d](https://github.com/14cole/20261028_GRIM/tree/91c53fe8c1774ec8b623cfed70f16566618f332d) from `claude/dazzling-clarke-601v96`. This branch adds the investigation in this directory only. The branch tip is the handoff commit. Use the pinned parent for experiments.

## Read the evidence

- [Full investigation and limitations](PO_Investigation.md)
- [Individual levels and errors](core/absolute.csv) and [model-to-model changes](core/contrasts.csv)
- [Counts by model](core/summary.csv), [direction reversals](core/contrast_summary.csv) and [component tests](core/study_summary.csv)
- [Offline look viewer](core/PO_looks.html) with azimuth, elevation, polarization and reference refinement filters. Open the downloaded HTML locally.
- [3D full-wave reference and rerun guide](core/README.md), [round-body checks](round/ROUND_VALIDATION.md), [material and memory experiments](reuse/README.md), [timings](reuse/results.md) and [geometry and workflow defects](ops/REPORT.md)
- [Original review, P1–P13, 360° results and scripts](PO_SOLVER_CROSS_REVIEW.zip)

The primary checks are the integrity of the reference solver against Mie, numerical refinement of the reference at each look, the sign of the predicted changes between models, and the equivalence of every speed prototype to its baseline. The full-wave finned models are synthetic PEC fixtures at 1 and 3 GHz. The report identifies where absolute accuracy remains unknown, including on the supplied rocket. The 0.5 dB reference screen is an empirical choice. Each table retains the excluded samples.

## Replay the recorded results

From the root of this branch, with Python and NumPy installed, run the following. It reads the supplied raw complex fields, rebuilds 15 derived files in a temporary directory and compares their bytes. This tests the tables and viewer independently of an electromagnetic rerun.

```bash
python -B PO_SOLVER_CROSS_REVIEW/core/replay.py
```

## Rerun the numerical work

The numerical harness checks the exact revision. From the root of this branch, use Bash to prepare a detached worktree and a separate writable copy of the experiments. The worktree uses the original code and the experimental outputs stay in the copy.

```bash
set -e
base=91c53fe8c1774ec8b623cfed70f16566618f332d
work=$(mktemp -d)
git worktree add --detach "$work/grim" "$base"
cp -R PO_SOLVER_CROSS_REVIEW "$work/review"
export GRIM_ROOT="$work/grim"
export PYTHONPATH="$GRIM_ROOT:$GRIM_ROOT/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$work/review"
bash core/run.sh "$GRIM_ROOT"
```

See the individual guides above for dependencies, separate round-body and GUI experiments, and the reuse benchmarks. The scripts write outputs in the working copy. Shared-host timing differences are expected.

Please report each reproduced, partly reproduced or disputed result on issue 81 with the input, reference, frequency, azimuth, elevation, polarization, signed differences and refinement changes where applicable. Distinguish implementation defects and limitations of the method from numerical variation and uncertainty in the independent reference.
