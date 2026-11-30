# Reproducing the controller and precision failure

Repository `14cole/20261028_GRIM`, research branch `codex/ghost-precision-controller-followup-2026-11-30`. The research branch includes the actual controller. The P1 fix has a separate branch and PR. From a clone with the remote refs available:

```bash
REPO=$(git rev-parse --show-toplevel)
SCRATCH=$(mktemp -d)
export MAIN="$SCRATCH/main" CAND="$SCRATCH/candidate"
git -C "$REPO" worktree add --detach "$MAIN" 0ebf02758a37f65237cc5fbadea7dda5f31b1892
git -C "$REPO" worktree add --detach "$CAND" origin/codex/ghost-precision-controller-followup-2026-11-30
export AUDIT="$CAND/audits/codex-2026-11-30/precision-controller-review"
cd "$AUDIT"
sha256sum --quiet -c SHA256SUMS
for archive in evidence/*.tar.xz; do tar xJf "$archive"; done
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python VERIFY.py
python witness_error.py
```

The verifier reads the saved NumPy/GRIM fields with pickle disabled, checks archive CRCs, and recalculates the decisive counterexample and reference closure. Run the public controller from scratch using the literal twin geometry. The three jobs write native GRIM exports and per-process wall time and RSS. Compare each against both independent codes.

```bash
cd "$AUDIT/crosscheck"
for gate in original max80 all80; do python replay.py "$CAND" "$gate"; done
python verify_replay.py
python rescore.py | cmp rescore.json -
```

For fresh reference solves, complete-job timings, refusal and condition tests, follow the run commands in each directory’s REPORT.md. Use a fresh copy when a launcher can reuse a completed result. `gap/witness.sh` and `gap/verify_witness.py` reproduce the diagnostic on the two original rectangles. `curved/` contains both literal polygon and intended smooth analytic checks. `coated/` contains independently refined exact/offset mode tests. `guard/` documents 180 fresh processes and separates cases a live screen would skip from intentional bypass controls. `controller/` contains the branch-entry, resource forecast and refusal tests. `repair/` contains the separate patch validation. `crosscheck/` contains Claude’s original 576-row sweep plus raw fields and reference inputs. CPU affinity can be adapted to the local cpuset. The OS, compiled kernel hashes and dependency versions used here are in environment.json. Windows and a physical 32 GB desktop were untested.

For the P1 regression, use a worktree at `592025457cbd45260dc0e5dd89000a84c8c70a8e`. From `tools/GHOST` run `python -m unittest discover -s tests -p test_p1_near_quadrature.py -v`. There are 18 bounded cases when the native kernel is available.
