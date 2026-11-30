# Reproduce the GHOST corner-grading investigation

Repository `14cole/20261028_GRIM` · Research branch `codex/ghost-corner-grading-2026-11-30` · Audit directory `audits/codex-2026-11-30/corner-grading`.

## Open the evidence

From a clone with the research branch available, use a fresh scratch directory. The commands below export the research material and use clean worktrees for the production comparison. `SCRATCH` can point to an existing working directory. The new subdirectories must be available.

```bash
REPO=$(git rev-parse --show-toplevel)
SCRATCH=$(mktemp -d)
DIR=audits/codex-2026-11-30/corner-grading
RESEARCH=origin/codex/ghost-corner-grading-2026-11-30
BASE=0ebf02758a37f65237cc5fbadea7dda5f31b1892
git -C "$REPO" archive "$RESEARCH" "$DIR" | tar xf - -C "$SCRATCH"
export AUDIT="$SCRATCH/$DIR" CHECKOUT="$SCRATCH/main" FIXED="$SCRATCH/p1-fix"
git -C "$REPO" worktree add --detach "$CHECKOUT" "$BASE"
git -C "$REPO" worktree add --detach "$FIXED" "$BASE"
cd "$AUDIT"
sha256sum --quiet -c SHA256SUMS
for a in evidence/*.tar.xz; do tar xJf "$a"; done
```

The nine archives preserve exact inputs, original raw complex amplitudes, per-run records, monitored timeouts and extraction paths used by the scripts. `.grim` outputs and `.npz` outputs are both NumPy-compatible ZIP containers. The documentation and runners are ordinary browsable source files alongside the archives. Read `environment.json` for the operating system, package versions, cgroup limits and hashes of the shipped `.so` binaries. Use the repository’s Python dependencies and the versions recorded there for close reproduction. Select a permitted logical CPU if the listed CPU indices are unavailable on another host.

## Recompute the numerical checks

Run in the exported audit directory after unpacking. The first two commands independently check stored native fields and compressed diagnostics. The others rebuild metrics from the retained arrays. To reproduce fresh-process clocks rather than recompute summaries, follow the indicated per-study run commands in a fresh copy. Several runners intentionally skip a label if an existing result is present.

```bash
(cd shapes && python verify.py)
(cd compressed && python verify.py)
(cd interfaces && python summarize.py && python summarize_extra.py)
(cd segmentation && python compare.py && python score15.py)
(cd rule && python analyze.py && python tables.py)
(cd p1 && python summarize.py)
(cd probe-free && python collect.py)
```

## Reproduce the P1 repair from source

Apply the candidate only to the disposable `FIXED` worktree. The deterministic regression has its own work bound and expected behavior on an unfixed source tree. The original one returns status 1 with 6 passes and 12 failures. The repaired one returns 0 with 18 passes. No library build is required on the Linux configuration tested here.

```bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
git -C "$FIXED" apply --check "$AUDIT/p1/candidate.patch"
git -C "$FIXED" apply "$AUDIT/p1/candidate.patch"
python "$AUDIT/p1/regression.py" "$CHECKOUT" "$SCRATCH/reg-main.json"
python "$AUDIT/p1/regression.py" "$FIXED" "$SCRATCH/reg-fixed.json"
python "$AUDIT/kernel/check.py" "$FIXED" "$SCRATCH/high-precision-native"
python "$AUDIT/kernel/check.py" "$FIXED" "$SCRATCH/high-precision-python" --python
```

## Fresh-run index

| Report | Inputs and measurements |
|---|---|
| `protocol/PREREGISTRATION.md` and each study’s preregistration | Initial hypotheses, fixture and accuracy criteria. Follow-up interventions and validation controls are identified in the reports. |
| `p1/REPORT.md` and `kernel/REPORT.md` | Public Automatic/Dense/Compressed reachability, panel pair, sampled stacks, candidate patch, bounded regression, independent integral and same-mesh field oracle. |
| `shapes/REPORT.md` | Notched PEC, open finite-impedance sheet, smooth faceted-circle control, separate uniform references, costs at equal target. |
| `interfaces/REPORT.md` | Partial-coating junction, 25 µm coating, 240 µm PEC gap, both-channel gate outcomes, facing-tip intervention, 15 GHz control. |
| `compressed/REPORT.md` | Instrumented production Compressed operator, ranks, geometric admissibility, coefficient requests, operator bytes, process peak and times. |
| `segmentation/REPORT.md` | Same body represented by six or 48 primitives, genuine-bend control, 4 and 15 GHz. |
| `rule/REPORT.md` and `rule/TABLES.md` | Three interior angles, P1/P2/P3, ratios/layers, theory, tested policy, matched-budget and higher-frequency controls. |
| `probe-free/REPORT.md` | Independent weak combined-field and point collocation, four exact resonances plus offsets, shipping comparisons. The evidence archive includes the independent reference arrays and provenance. |
| `claude-replay/REPORT.md` | Replay of Claude’s original wedge and arithmetic/threshold cross-check of Claude’s archived rows. Its scripts take `CLAUDE_STUDY`, the directory `audits/claude-2026-11-29/discretization-study` at commit `f48a8b1dccf088156d163bde7b4b608da307e929`. |

The published payload was extracted in a second directory. All 310 `.npz` and 183 `.grim` containers passed CRC and array-read checks (5,459 members). Twelve verification and summary scripts were run against the extracted records. The regenerated numerical summaries matched their archived counterparts. The numerical experiments and this archive verification are separate operations.
