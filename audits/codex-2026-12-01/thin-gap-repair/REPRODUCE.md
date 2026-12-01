# Reproduction

Use a checkout of this validation branch to obtain the drivers. The production checkout should be at `31b5c37`, the baseline at `394f782`, and Claude's evidence checkout at `5258c06`. The pair harness uses fork and resource limits on Linux. The Windows check uses the distributed DLL. Host details, per-run records, literal inputs and complex fields are included in the result archives.

From this report directory on Linux, set `CANDIDATE`, `BASELINE` and `CLAUDE` to those three absolute checkout paths. Use a new output directory for a timing series. The four alternating pairs use a fresh Python process per job. For the reported timing series the parent and its children were pinned to one logical CPU. Choose a CPU in the current process's allowed set if pinning elsewhere.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
evidence="$CLAUDE/audits/claude-2026-12-01/guard-review"
PYTHONPATH="$CANDIDATE/tools/GHOST" python -m unittest discover -v -s "$CANDIDATE/tools/GHOST/tests"
bash sweep/run.sh "$CANDIDATE" "$evidence" results/sweep
bash sweep/batches.sh "$CANDIDATE" "$evidence" results/sweep
python sweep/score.py "$evidence/results" results/sweep native numpy
python bench/run_pairs.py --baseline "$BASELINE" --candidate "$CANDIDATE" --output results/bench --counts --pairs 4
mkdir -p results/held
GRIM_ROOT="$CANDIDATE" python held/replay_held.py "$CLAUDE/audits" 5 8 candidate results/held/held5_candidate
GRIM_ROOT="$CANDIDATE" python held/replay_held.py "$CLAUDE/audits" 5 8 reference results/held/held5_reference
GRIM_ROOT="$CANDIDATE" python held/replay_held.py "$CLAUDE/audits" 8 12 candidate results/held/held8_candidate
GRIM_ROOT="$BASELINE" python held/replay_held.py "$CLAUDE/audits" 8 12 candidate results/held/held8_stock
python exploratory/exploratory.py "$CANDIDATE" results/dense-strip 30 --factorization dense
python exploratory/exploratory.py "$CANDIDATE" results/compressed-strip 30 --factorization compressed
```

For Windows, run `python audits/codex-2026-12-01/thin-gap-repair/windows_check.py` from the validation checkout root using the distribution dependencies. The script verifies native library loading, the compiled and fallback tests, both outcomes of the Dense exploratory driver, the actual thin-gap pair count, and the entire TE/TM angular field against Linux stock.

[Windows job](https://github.com/14cole/20261028_GRIM/actions/runs/46680770972)
