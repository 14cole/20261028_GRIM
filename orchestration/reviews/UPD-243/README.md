# UPD-243, GHOST: three small points of Codex's second round (guide and test only)

d52dfeae, on `main` 030e6faf. Two guides and one test change. The solver stays as it is.

- **Sign in the thin-layer law.** The guide now has the plus that the code has, and that my own derivation gives.
- **Weak differences of two runs.** The guide says that the difference of two Automatic runs can be several dB off about 80 dB or more below the body, and that fixed cubic meshes for both runs help. I repeated two of its five rows with [`fixed_runs.py`](fixed_runs.py), against meshes 1.6 times finer, all looks within 20 dB of the difference's peak:

| Panel and filled gap | | Below the panel | Automatic ([earlier](../../cross_review/results/codex_second_round/README.md)) | Fixed cubic meshes |
| --- | --- | --- | --- | --- |
| 1,115 x 152 mm, 0.5 x 1 mm, 3.02 GHz | VV | 82 dB | -8.1 dB | -0.02 dB |
| | HH | 107 dB | +6.7 dB | +0.9 dB |
| 620 x 95 mm, 0.5 x 10 mm, 2.97 GHz | HH | 102 dB | +5.4 dB | -0.7 dB |

- **Groove series at 9 degrees.** The test's series no longer divides by zero there. The old case stays in the test with the same limits, and an 8 mm wide groove at 9 degrees is new.

`test_twod_small_bodies` (5) and `test_twod_corner_grading` (11) pass on Python 3.11 and 3.13. Windows runs on `main` after the merge.

    OPENBLAS_NUM_THREADS=1 python -W ignore fixed_runs.py CHECKOUT D 3.02 A 2.97
