# UPD-242: GHOST 2-D, Automatic uses cubic elements for small bodies too

GHOST session, commit `fa05ec33`, on top of `main` with UPD-236. Reviewed on 2026-12-29 and 30. The owner approved the new default and its results in that session.

**Result: right.** Automatic now starts every small body (below 512 elements) with a pair of quadratic and cubic meshes, as it already did for larger ones. Before, small bodies got two linear meshes. The whole body was right within a fraction of a percent of its peak before as well; what gains is the small difference between two runs, such as a panel with a gap less the same panel without it.

## A gap, groove, step or bead in a metal panel, less the panel without it

[`gap_less_skin.py`](gap_less_skin.py): random panels, 80 to 300 mm by 20 to 80 mm, 1 to 10 GHz, against cubic meshes with more elements. Largest error in dB within 20 dB of the difference's peak:

| Seed | Before: panels, VV worst, HH worst | Now: panels, VV worst, HH worst |
|---|---|---|
| 1 | 9, 0.89, 1.90 dB | 8, 0.03, 0.03 dB |
| 2 | 28, 5.25, 16.43 dB | 20, 0.01, 0.03 dB |
| 3 | 40, 2.00, 3.21 dB | 41, 0.06, 0.23 dB |

Larger panels on both sides of the limit of 512 elements, 38 of them: at most 0.03 dB in VV and 0.70 dB in HH. The worst are pairs whose two panels start with different meshes, as in `main` before.

## 232 random small bodies

[`small_bodies.py`](small_bodies.py): plates, wedges, cards, coated and dielectric bodies, gaps, several bodies, and five kinds of absorbers on metal, 0.05 to a few wavelengths large. Error of the field against the finest mesh, in percent of its peak:

| Seed | Compared | Median, before and now | Largest, before and now | Time of all bodies, before and now |
|---|---|---|---|---|
| 1 | 38 | 0.0181, 0.0001 | 0.222, 0.003 | 22, 30 s |
| 2 | 53 | 0.0245, 0.0002 | 0.531, 0.009 | 22, 24 s |
| 3 | 42 | 0.0265, 0.0002 | 0.259, 0.008 | 20, 47 s |
| 4 | 40 | 0.0228, 0.0001 | 0.875, 0.008 | 15, 23 s |
| 101, absorbers | 20 | 0.0102, 0.0002 | 0.227, 0.078 | 20, 20 s |
| 102, absorbers | 20 | 0.0081, 0.0005 | 0.135, 0.064 | 16, 19 s |
| 103, absorbers | 19 | 0.0059, 0.0002 | 0.059, 0.008 | 13, 14 s |

None is refused that was solved before, three that were refused now give a result, and none is worse by more than 1.5 times and 0.05%. Three absorbers fall back to linear elements.

## Other checks

- [`round_exact.py`](round_exact.py): round cylinders with 120 sides, 0.03 to 0.8 wavelengths, bare, coated and dielectric, against the exact series: at most 0.011% of the peak off, before 0.025%.
- [`ways.py`](ways.py): several frequencies in one run give the same numbers as each alone; three processes within 3e-14; a mesh sized by a reference frequency within 1e-5 of the usual one; fixed element counts and a stop work as before.
- Read completely. The limit of the condition number in `test_twod_corner_grading.py` goes from 2e5 to 1e6, because cubic elements reach 7.7e5. The fault that this test guards against gave 1.4e6 and is still caught.
- Codex reviewed the same commit with solvers of its own and supports it (issue 81, GHOST items 1 to 15).

Complete tests on `main` with this update: Linux 121 of 121 files, 1,598 tests (5 new); Windows (Python 3.11.9) 107 of 107 test files, 14 of 14 probes, GHOST's folder alone 318 tests, 4,906 random actions without an error; 1,818 random actions on the GHOST tab on Linux without an error. Of the recorded results, five of the 2-D solver moved, by at most 0.001% of the peak. The two changed test files also pass on Python 3.13.

## What stays

- Runs of small bodies take about as long as before, some up to twice as long.
- A gap less its skin across the limit of 512 elements was up to 0.7 dB off in these panels (0.3 to 0.45 m wide, 6 to 14 GHz).
- Very narrow or shallow filled seams in wide panels can be several dB off where their return lies about 80 dB or more below the panel's: [cases from Codex, repeated](../../cross_review/results/codex_second_round/README.md#narrow-seams-in-wide-panels-ghost-item-1).
- A round body drawn with few straight sides is solved as drawn: with 16 sides a coated cylinder is up to 21 dB off the smooth circle in a deep minimum, with 128 sides 1.5 dB (Codex, not repeated).

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore small_bodies.py CHECKOUT auto SEED SECONDS OUT.npz
    OPENBLAS_NUM_THREADS=1 python -W ignore small_bodies.py CHECKOUT fine SEED FIRST LAST FINE.npz
    python small_bodies.py compare OLD.npz NEW.npz FINE.npz
    OPENBLAS_NUM_THREADS=1 python -W ignore gap_less_skin.py CHECKOUT SEED SECONDS [large]
