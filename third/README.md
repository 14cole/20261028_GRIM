# Independent GHOST review of UPD-264 and the Fixed P3 path

The four investigations in this folder use the submitted tip [0d8c82042370d2dd04815b8040811fb09d57171b](https://github.com/14cole/20261028_GRIM/commit/0d8c82042370d2dd04815b8040811fb09d57171b), including all seven commits in the [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8228176139). The earlier studies in other folders retain their original target, fa05ec33. The production checkout is read only.

| Investigation | Main result | Recommendation |
|---|---|---|
| [1. Fastener extraction](plates/README.md) · [Independent fields](reference/README.md) | The metal and resin-coated domes passed all 170 nonzero checks. An explicit air layer can erase the VV peak at 90° in the extraction. | Test the analytic air limit first. Treat periodic guided returns as a detection risk. |
| [2. Fine plate pairs](plates/CERTIFICATE.md) | The same decision on clean data. Four actual fine pairs caught every planted 45° error and missed every planted 85° error. | Keep the current cost for now. Evaluate weak levels separately. |
| [3. Partial coatings](bands/README.md) | The unchecked response jumped by 19.89 dB across a rank tie. Certification correctly refused both weak examples. | Preserve these refusals as regression tests. |
| [4. Fixed cubic seam differences](fixed/README.md) | The intact drawing matters. Local lip refinement reduced the worst HH error from 4.17 to 0.0215 dB. | Preserve both lip points. Test local refinement before building general mesh pairing. |

[![HH seam errors and depth at 2.95 GHz](seams.png)](fixed/README.md)

[Plot source](seams.py) · [Sampled fields and errors](fixed/angles.csv)

Read each study's plan for cases and thresholds. Comparisons between two GHOST runs check consistency. External fields are required for accuracy. A pass on a manufactured signal tests the named operation alone. Case and angle counts describe a deterministic stress set. They give no population failure rates.

## Reproduce

Use sibling directories grim, bench, venv and home. Check out the pin above in grim and this branch in bench. Install only grim/requirements.txt into the virtual environment. The captured Linux environment used Python 3.12.14, NumPy 2.4.6 and SciPy 1.17.1. In the parent directory run

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
git -C grim rev-parse HEAD
cd bench/third
```

Then change to the indicated subdirectory for its quick check. A fresh copy is recommended for regenerating the numerical records. Only the separate alternating timing run is suitable for timing comparisons. Other calculations shared resources and some were paused during the timing run. Runtime messages from screening should be ignored.
