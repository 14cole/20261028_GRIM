# Linux distribution GUI regression

The eight-edge PEC notch passed through the integrated GRIM/GHOST desktop application in the repository distribution at cfd8b3fd6e89789a05a7672292d9acb982bc5739. The harness started the shipping GRIM entry point, opened GHOST, clicked **Load** in Geometry, selected the file in the Qt file dialog, selected meters and the frequency/angle sweep, and clicked **Run Solver**. The original worker, quality checks, export and GRIM dataset import all ran. Qt used its offscreen platform. A physical display, Windows and interactive mouse handling by a user are separate coverage.

The 2.5 GHz Standard Automatic run used Dense, first-order panels, automatic geometry counts and default corner grading. It published 180 monostatic azimuths from 0° to 358° in 2° steps, at 0° elevation, with both complex channels. All 53 panels passed the algebraic and mesh-comparison gates. The maximum absolute complex difference divided by each reference channel's own peak was 8.13e-16 TE and 2.15e-15 TM. The acceptance limit for this software regression was 1e-10. This checks consistency with the earlier Linux repair-branch solve using the same solver.

The archived fields and fixture came from codex/ghost-precision-controller-followup-2026-11-30 at 22f04f5, in audits/codex-2026-11-30/precision-controller-review/evidence/repair.tar.xz. The harness checked the angle, elevation, frequency and polarization mapping as well as every complex value. The new notch.grim is the actual GUI export that GRIM loaded.

From clicking Load to the export signal took 1.208 s. GRIM finished loading the exported dataset at 1.381 s. Peak RSS for the integrated application was 313.7 MiB. These are single-run observations with Qt test events, native-call observation and completion polling in process. The timings exclude application startup. GUI settings kept the automatic BLAS and assembly controls. OPENBLAS_NUM_THREADS and OMP_NUM_THREADS in the launch environment were both 1.

Successful instrumented wrapper returns confirm the table evaluator, far quadrature/scatter and near quadrature in this solve. All four bundled shared libraries were mapped. BoR was not run. The package versions and individual call counts are in gui_result.json.

## Reproduce on Linux

Use Python 3.12, a fresh output directory and the dependencies pinned in the release requirements.txt.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen python gui_notch.py /path/to/GRIM /tmp/ghost-gui-new-run
```

The script checks the imported dataset count, gate outcomes and the per-channel field tolerance and writes gui_result.json and notch.grim. The fixture and regular-fixed-stock.npz must sit beside gui_notch.py.
