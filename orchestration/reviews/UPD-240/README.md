# UPD-240: four small faults of the PO Solver from Codex's review

PO Solver session, commit `c7edff98`, on top of UPD-235. Reviewed on 2026-12-29. It corrects P1, P5, P6, P7 and the sentences of the guide from [Codex's review](../../cross_review/results/po_codex/README.md).

**Result: right.** In `main` since 2026-12-30, together with UPD-212, 216, 232 and 235, on which it builds.

| | What was wrong | Checked |
|---|---|---|
| Units (P1) | A result written by a script with `units='m'` opened as inches | Every name for the units that GRIM accepts: 18 of 18 now stand in the result as the tabs know them, before 8 of 18 |
| 0 ohm (P5) | A coating of exactly 0 ohm was not metal | Random rockets with fins and two coatings, one of them 0 ohm at some frequencies, against bare metal in its place: the same where the 0 ohm coating stands first in the list. See below for the other case. The other frequencies don't change |
| Many frequencies (P7) | 10,001 frequencies on a coated body took 2 GB | 601 frequencies in parts of 500 against all at once, all bounces, one and two workers: the same field to 6e-17 m, the same number of bounces, 210 instead of 249 MB and 16 instead of 18 s |
| Use in Assembly (P6) | The marked run went to Assembly although the plot left it out | Read, and covered by the session's test |

P3 (two copies of GRIM that finish a file of the same new name in the same moment) is left as it is. The session's reason holds: on Windows a virus scanner can hold the empty file that would reserve the name, and then the finished result could not be saved.

## A trifle next to it, older than this update

Where two coatings meet on smooth skin, GRIM adds the return of the seam. It measures the direction of the look from the face whose coating stands later in the list. At a bend of the mesh the two faces lie in slightly different planes, so the answer depends a little on the order of the coatings: two lossy coatings the other way around change 22 to 66 of 192 levels by more than 0.01 dB, at most 0.47 dB. With a 0 ohm coating that stands later in the list, single weak looks are up to 5.4 dB off bare metal, one of 3,744 by more than 3 dB. The nose had only five steps there, a bend of 2.7 degrees at the seam.

[`coating_seam.py`](coating_seam.py) sets the seam against GHOST's exact solution, for a rocket 1.6 m long whose nose or tube is coated. Taking both faces in their mean plane instead changes the average within 30 degrees of the nose by 0.1 dB at most with a coated nose, and by 0.3 to 1.3 dB (HH) with a coated tube. The latter comes closer to the exact answer, but by a jump of its own within the bend of the mesh. That is no remedy, so nothing is asked for.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore small_faults.py CHECKOUT zero|parts|units [SEED]
    OPENBLAS_NUM_THREADS=1 python -W ignore coating_seam.py CHECKOUT GHZ nose|tube
