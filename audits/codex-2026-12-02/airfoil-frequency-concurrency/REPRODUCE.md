# Reproduce the airfoil concurrency study

Use the root-level example from the same repository. The runner drives the Qt Solver tab offscreen and exports a normal .grim result. Both trees need Python with the repository requirements, including PySide6, NumPy and psutil. Use the shipped native libraries for your platform. The packaged Mac launcher can provision a Mac environment with `./Launch_GRIM.command --check`. Linux runs used Python 3.12.

From a clone, create independent worktrees and extract the evidence archive beside this file.

```bash
git fetch origin main codex/ghost-airfoil-frequency-concurrency-2026-12-02
git worktree add --detach ../airfoil-release 9160d4d
git worktree add --detach ../airfoil-candidate 28f9c8d
export RELEASE="$(cd ../airfoil-release && pwd)"
export CANDIDATE="$(cd ../airfoil-candidate && pwd)"
cd audits/codex-2026-12-02/airfoil-frequency-concurrency
unzip evidence.zip
```

Use the following commands to run new comparisons. Close other CPU-intensive applications while timing. Output paths must be new directories. On Linux the runner pins processes to four distinct allowed cores by default. macOS chooses cores through its own scheduler.

```bash
export QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$RELEASE/tools/GHOST"
python bench/gui_sweep.py "$RELEASE" release-local
export PYTHONPATH="$CANDIDATE/tools/GHOST"
python bench/gui_sweep.py "$CANDIDATE" candidate-local
python bench/gui_sweep.py "$CANDIDATE" candidate-local-repeat
export PYTHONPATH="$RELEASE/tools/GHOST"
python bench/gui_sweep.py "$RELEASE" release-local-repeat
python bench/analyze.py release-local candidate-local
python bench/analyze.py release-local-repeat candidate-local-repeat
python verify_study.py release-local release-local candidate-local candidate-local-repeat release-local-repeat
python plot_overlap.py release-local candidate-local overlap-local.png
```

The same `verify_study.py` accepts the recorded run directories, which contain the actual complex fields, worker events, summaries and resource samples. It checks live CPU and RAM grants at every worker transition. Process-tree RSS is the sum of simultaneous resident sizes and can count shared pages more than once.

To model a machine without running the matrices, use the real selector at explicit CPU counts and RAM budgets. A budget in this command is memory available to the solver after OS headroom, measured in GiB. It is distinct from the computer's installed memory.

```bash
python forecast/forecast.py "$CANDIDATE" forecast-local.json --angles 181 361 --cores 2 4 8 --budgets 4 6 8 12 16 24
python forecast/analyze.py forecast-local.json overlap-local.json
```
