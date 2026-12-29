# Item 7. Ten thousand seeded drawings

Every intended valid file produced finite VV and HH fields. Every injected defect produced a refusal that named the fault. There were no wrong refusals, invalid accepts, crashes or 90-second hangs.

| Geometry | Files | Parser refused | Audit refused | Solver refused | Solved |
|---|---:|---:|---:|---:|---:|
| 2D | 5,034 | 2,511 | 2,279 | 152 | 92 |
| Round | 4,966 | 2,462 | 2,477 | 4 | 23 |
| Total | 10,000 | 4,973 | 4,756 | 156 | 115 |

These are 10,000 archived .geo files with distinct seeds, including 9,885 intentional defects across 33 classes. The campaign emphasizes malformed inputs. It covered syntax, nonfinite data, disconnected and reversed edges, overlaps, intersections, missing and active materials, bad mesh counts and open conductors. It ran the production parser, GeometryAudit and the actual 1 GHz single-mesh survey entry points for every drawing that reached them. The 156 solver refusals were 148 open 2D TYPE 2 conductors unsupported in TE and eight contradictory type declarations. This is a Linux backend exercise. It does not measure everyday failure rates or test dialogs, file selection, Windows behavior or sweep stability. Numerical checks cover small contours. They do not establish absolute field accuracy.

## Invariants

All 211 primary checks and 144 supplemental channel checks passed. The 43 linked drawings cover four 2D and three round groups. The remaining 72 valid drawings were each solved a second time with a simultaneous mirror, shift and conversion to inches. The largest combined discrepancy was 3.13e−9 of the per-channel peak. All valid 2D files include conductors, impedance boundaries, free impedance sheets, lossy dielectrics or a vacuum shell over PEC. The round set covers conductors and impedance boundaries.

| Check | Largest normalized discrepancy |
|---|---:|
| Power against field magnitude, 115 drawings | 2.68e−16 |
| 2D translation, rotation, mirror or units | 1.32e−15 |
| Round axial translation, mirror or units | 6.67e−9 |
| Split an edge, both geometries | 0.03321% |
| Vacuum over 2D PEC | 0.91334% |
| 2D reciprocity | 0.01307% |
| 2D optical theorem | 0.10510% |
| 12 versus 24 directions in scattered power | 3.93e−11 |

Each field comparison uses maximum absolute complex change divided by reference peak amplitude. For the optical theorem use maximum absolute width change divided by maximum scattering width. Reciprocity and energy are limited to the four lossless 2D bases, with 24 by 24 direction pairs per polarization. The analytic PEC circular series agrees under doubling the angular and modal resolutions to below 1e−14 on this check. Injecting a 1% peak error into one exchange, scaling the entire matrix by 3% and shifting the predicted moving-field gain by 0.1% each tripped the relevant test. See controls.txt and summary.txt.

The largest discrepancy was VV in the vacuum-shell control. Running both shapes on the same monostatic path at 20, 40 and 80 panels per wavelength reduced the complex difference from 0.91333% to 0.18333% to 0.04974% of peak. The largest level differences on that comparison fell from 0.07240 to 0.01331 to 0.00332 dB. This is consistent with mesh error. No threshold changed.

## Reproduction

Use the requested virtual environment with grim/tools/GHOST on PYTHONPATH. From this folder, `python run.py 0 6 115` prints fresh results for a bare body, its air layer and a contradictory drawing. `python fine.py` repeats the denser control. To rerun everything, copy the scripts and seeds.csv, drawings.zip and extra.zip into an empty directory. Run `python run.py`, `python score.py`, `python run.py extra` and `python extra.py`. The full main run resumes completed IDs from results.jsonl. `python cases.py` and `python extra.py generate` regenerate the archives. All 10,000 original entries have been compared byte for byte with regenerated contents. The archived inputs were read as UTF-8 through ZipFile.

The original limits and reference equations are in PLAN.md. Details by ID are in outcomes.csv, laws.csv, extra.csv, results.jsonl and extra.jsonl. Power is checked before storage. The bistatic matrices in the primary log preserve both real and imaginary components so the reciprocity and power checks are repeatable. Diagnostic phrase matching in score.py associates GHOST's messages with the preassigned defect labels. Rerunning against different message wording requires fresh review.
