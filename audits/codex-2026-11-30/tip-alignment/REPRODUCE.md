# Reproducing the facing-tip mesh investigation

This branch adds only research files under `audits/codex-2026-11-30/tip-alignment/` to production commit `cfd8b3fd6e89789a05a7672292d9acb982bc5739`. The shipped mesh options are those of merged PR 9. The earlier controller under examination is obtained separately at `22f04f5e156e28b7d3c1d240e8ba820aa8acd47c`. Record results in new scratch directories if rerunning jobs.

```bash
REPO=$(git rev-parse --show-toplevel)
SCRATCH=$(mktemp -d)
export MAIN="$SCRATCH/production" CAND="$SCRATCH/previous-controller" CPU=1
BRANCH=origin/codex/ghost-tip-alignment-2026-11-30
DIR=audits/codex-2026-11-30/tip-alignment
git -C "$REPO" archive "$BRANCH" "$DIR" | tar xf - -C "$SCRATCH"
git -C "$REPO" worktree add --detach "$MAIN" cfd8b3fd6e89789a05a7672292d9acb982bc5739
git -C "$REPO" worktree add --detach "$CAND" 22f04f5e156e28b7d3c1d240e8ba820aa8acd47c
cd "$SCRATCH/$DIR"
sha256sum --quiet -c SHA256SUMS
for a in evidence/*.tar.xz; do tar xJf "$a"; done
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python VERIFY.py
```

The standalone geometry experiment can generate a candidate `.geo` without starting GHOST. The input cutoff and layer settings below are the tested values for the twin, in metres. The `--unaligned` flag uses ordinary corner layers without designating the projected sites as additional refinement centers.

```bash
python detector/facing.py shipping/inputs/twin.geo "$SCRATCH/twin-graded.geo" "$SCRATCH/twin-plan.json" --frequency-ghz 4.4 --ppw 12 --layers 6 --gap-max-m 0.001
```

`detector/REPORT.md` and `geometry-check/REPORT.md` contain the self-tests and separately written known-coordinate controls. `solver/REPORT.md` covers the original, frozen, generated, shifted and matched-budget meshes plus complete-job repetitions. For a full rerun, in a fresh copy of `solver/` relocate the `fields/` directory, then run `bash complete.sh` and `python verify.py`. `shipping/REPORT.md` covers the presets available in the distributed GUI; `python shipping/run.py "$MAIN" --cpu 2` overwrites its 14 measured jobs. `claude-review/REPORT.md` explains the independent rescore of Claude’s 48 attempts. All studies keep refused outcomes. The literal inputs, raw complex fields, geometry plans and timing/RSS records are restored from the five archives to the paths used by the scripts. Single-threaded Linux measurements ran on a shared host with a four-core CPU quota and 16 GiB memory limit. Windows and physical 32 GB hardware were untested.
