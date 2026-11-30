# Reproduce the Automatic precision investigation

The research branch is `codex/ghost-automatic-precision-2026-11-30` in `14cole/20261028_GRIM`. Each of the eight studies has a browsable report, Python/shell sources and an evidence archive with paths relative to this audit directory. The raw archives contain the `.geo` files, native complex arrays, solver records and failures. The production baseline is `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. Linux and the bundled native libraries were used, with a cgroup CPU quota of four cores and a memory limit of 16 GiB, as recorded in `environment.json`. Windows and a physical 32 GB desktop were untested. Absolute times depend on the host and job scheduling. Timers and repeat counts are defined in each study.

From a clone with the research branch available, export to a scratch directory so a fresh run can write results freely.

```bash
REPO=$(git rev-parse --show-toplevel)
SCRATCH=$(mktemp -d)
DIR=audits/codex-2026-11-30/automatic-precision
git -C "$REPO" archive origin/codex/ghost-automatic-precision-2026-11-30 "$DIR" | tar xf - -C "$SCRATCH"
export AUDIT="$SCRATCH/$DIR" CHECKOUT="$SCRATCH/production"
git -C "$REPO" worktree add --detach "$CHECKOUT" 0ebf02758a37f65237cc5fbadea7dda5f31b1892
cd "$AUDIT"
sha256sum --quiet -c SHA256SUMS
for archive in evidence/*.tar.xz; do tar xJf "$archive"; done
OPENBLAS_NUM_THREADS=1 python VERIFY.py
(cd encoding && python score.py | cmp summary.json -)
(cd sheet && python score.py | cmp summary.json -)
(cd claude-crosscheck && python check.py | cmp summary.json -)
```

The verifier reads every NPZ/GRIM array with pickle disabled, checks archive CRCs, and independently recomputes four headline cases using both channels’ complex fields, native decision records and independent-reference spreads. These archive checks do not rerun GHOST. For fresh production runs use the commands in each study report, a scratch copy, and a CPU permitted by your cpuset. Some launchers reuse existing results. The previously generated independent references are included with geometry and provenance. Python package versions and compiled kernel hashes are in `environment.json`.

| Directory | Reproduction target |
|---|---|
| `p1-study` | Small-job public P1, direct replays, same-panel P2 and P3 comparisons, native counts and matched policies |
| `interfaces` | 240 µm gap, partial material junction, thin shell, three mesh references and seven published-P2 tests |
| `analytic` | Independent Nyström and circular series, matched literal polygons and six-limit comparisons across orders |
| `four-layer` | Full native meshes at each hp attempt, matched frozen-mesh intervention, guard and conditioning controls |
| `certification` | Controller source audit and reproducible exact synthetic sequence with known field error |
| `encoding` | Same physical shape, equivalent input encodings, native versus specified PPW, 4 and 15 GHz |
| `sheet` | Open finite-impedance sheet with two targets and ten physical mesh-count controls |
| `claude-crosscheck` | Independent recalculation of ten raw outputs / twenty complex field errors in Claude’s addendum |

The prior P1 cancellation repair and probe-free resonance investigation are documented on the parent research commit `f46096f5d7b03137831657722c462061aaf1deb9`, in `audits/codex-2026-11-30/corner-grading/`. That audit contains `p1/candidate.patch` and its deterministic regression. This follow-up uses unmodified production for its headline examples.
