# Can parity sectors share a compression?

Linux x64 on AMD EPYC 9V74 80-Core Processor, shared four-core quota, 4 native workers and BLAS threads. Use the 100 inch impedance rocket at 100 + 15j Ω on the survey mesh with the earlier edge ordering. Time compression only, after the full direct projection and before the double precision audit of every stored entry. Rows and columns count reduced currents in one sector. Use the median of the forward and reversed trials. CPU ratio divides ordinary by shared CPU seconds. MiB is cumulative process peak resident memory including the input and earlier audits. These are matrix approximation errors. No RCS was evaluated here.

## Rotation of the current pair

Let C send (J,M) to (−M,J). The nonlocal terms Z contain equal and opposite diagonal kernels and identical off-diagonal kernels. Cᵀ Z C = −Z. The impedance adds local terms which need separate treatment. A reflection of the mesh reverses the relative sign of the current types. For two symmetry lifts P and R check the relation C P = R S with S a signed permutation. Then Sᵀ Rᵀ Z R S equals −Pᵀ Z P only away from the local terms. Cut between complete current pairs and check the relation within each strip.

For distinct sectors, compress one strip and transfer the factors using S. For repeated sectors check that S is an involution. In the real sum and difference coordinates of each signed pair the nonlocal terms couple only opposite signs. Compress those two rectangles and transform their factors back. In both cases use the measured defect to retain exceptional rows exactly. Keep enough large rows to meet the strip error budget. Use orthogonal coordinate columns for these rows. A failed rank limit triggers ordinary compression including its dense fallback. All variants store complete factors for later use.

The table gives CPU times for both paths and wall time for each. MB counts the stored complex values in all sectors named in that row, using decimal units. Hold is the number of rows set aside before compression, per matrix. Width reports retained ranks in sector order. A D means dense. Error is the largest measured relative Frobenius error over all listed matrices. See [the method](../checks/sector_parity.py) and the JSON records in the commands below.

| GHz | Strip | Source leaves | Sectors | Rows × columns | Mode | Hold | Fallback | Width | MB | Wall s | CPU s | Ratio | MiB | Error |
|---:|---:|:---|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 7 | [8, 9) | 0, 4 | 587 × 584 | independent | – | no | 208, 210 | 3.92 | 0.6788 | 2.6791 | 1.000 | 204.2 | 9.869e-06 |
| 4 | 7 | [8, 9) | 0, 4 | 587 × 584 | shared | 16 | no | 222, 222 | 4.16 | 0.1206 | 0.4643 | 5.771 | 204.2 | 7.287e-06 |
| 4 | 7 | [8, 9) | 1, 3 | 587 × 584 | independent | – | no | 207, 208 | 3.89 | 0.1533 | 0.6187 | 1.000 | 204.2 | 1.025e-05 |
| 4 | 7 | [8, 9) | 1, 3 | 587 × 584 | shared | 16 | no | 222, 222 | 4.16 | 0.1154 | 0.4927 | 1.256 | 204.2 | 7.427e-06 |
| 4 | 7 | [8, 9) | 2 | 1,174 × 1,168 | independent | – | no | 408 | 7.64 | 0.1796 | 0.7195 | 1.000 | 206.7 | 1.057e-05 |
| 4 | 7 | [8, 9) | 2 | 1,174 × 1,168 | shared | 32 | no | 441 | 8.26 | 0.1861 | 0.7738 | 0.930 | 206.7 | 8.803e-06 |
| 4 | 5 | [8, 12) | 0, 4 | 590 × 2,342 | independent | – | no | 43, 43 | 2.02 | 0.2370 | 0.8228 | 1.000 | 353.4 | 1.157e-05 |
| 4 | 5 | [8, 12) | 0, 4 | 590 × 2,342 | shared | 0 | no | 43, 43 | 2.02 | 0.2028 | 0.7780 | 1.058 | 353.4 | 1.157e-05 |
| 4 | 5 | [8, 12) | 1, 3 | 590 × 2,342 | independent | – | no | 44, 43 | 2.04 | 0.2536 | 0.9983 | 1.000 | 353.4 | 1.242e-05 |
| 4 | 5 | [8, 12) | 1, 3 | 590 × 2,342 | shared | 0 | no | 44, 44 | 2.06 | 0.1716 | 0.6879 | 1.451 | 353.4 | 1.101e-05 |
| 4 | 5 | [8, 12) | 2 | 1,180 × 4,684 | independent | – | no | 91 | 4.27 | 0.2446 | 0.9438 | 1.000 | 353.4 | 8.164e-06 |
| 4 | 5 | [8, 12) | 2 | 1,180 × 4,684 | shared | 0 | no | 91 | 4.27 | 0.2000 | 0.7045 | 1.340 | 353.4 | 9.467e-06 |
| 4 | 7 | [8, 16) | 0, 4 | 587 × 4,651 | independent | – | no | 213, 212 | 17.81 | 0.4724 | 1.8627 | 1.000 | 448.4 | 1.232e-05 |
| 4 | 7 | [8, 16) | 0, 4 | 587 × 4,651 | shared | 16 | no | 223, 223 | 18.69 | 0.2735 | 1.0938 | 1.703 | 448.4 | 1.037e-05 |
| 4 | 7 | [8, 16) | 1, 3 | 587 × 4,651 | independent | – | no | 214, 212 | 17.85 | 0.3831 | 1.5344 | 1.000 | 448.4 | 1.224e-05 |
| 4 | 7 | [8, 16) | 1, 3 | 587 × 4,651 | shared | 16 | no | 224, 224 | 18.77 | 0.2156 | 0.8685 | 1.767 | 448.4 | 1.036e-05 |
| 4 | 7 | [8, 16) | 2 | 1,174 × 9,302 | independent | – | no | 420 | 35.20 | 0.9369 | 3.7313 | 1.000 | 474.8 | 1.074e-05 |
| 4 | 7 | [8, 16) | 2 | 1,174 × 9,302 | shared | 32 | no | 449 | 37.63 | 0.7464 | 2.8581 | 1.306 | 474.8 | 9.848e-06 |
| 6 | 15 | [16, 20) | 0, 4 | 729 × 2,912 | independent | – | no | 316, 315 | 18.38 | 0.4455 | 1.6844 | 1.000 | 531.7 | 1.162e-05 |
| 6 | 15 | [16, 20) | 0, 4 | 729 × 2,912 | shared | 34 | no | 336, 336 | 19.57 | 0.2422 | 0.9693 | 1.738 | 531.7 | 9.757e-06 |
| 6 | 15 | [16, 20) | 1, 3 | 729 × 2,912 | independent | – | no | 315, 315 | 18.35 | 0.6377 | 2.3800 | 1.000 | 531.7 | 1.181e-05 |
| 6 | 15 | [16, 20) | 1, 3 | 729 × 2,912 | shared | 34 | no | 336, 336 | 19.57 | 0.3994 | 1.5959 | 1.491 | 531.7 | 9.854e-06 |
| 6 | 15 | [16, 20) | 2 | 1,458 × 5,824 | independent | – | no | 643 | 37.46 | 1.0048 | 3.9448 | 1.000 | 531.7 | 9.143e-06 |
| 6 | 15 | [16, 20) | 2 | 1,458 × 5,824 | shared | 68 | no | 676 | 39.38 | 0.4146 | 1.5959 | 2.472 | 531.7 | 9.181e-06 |
| 6 | 12 | [16, 24) | 0, 4 | 736 × 5,825 | independent | – | no | 54, 55 | 5.72 | 0.1559 | 0.5724 | 1.000 | 653.1 | 1.213e-05 |
| 6 | 12 | [16, 24) | 0, 4 | 736 × 5,825 | shared | 0 | no | 55, 55 | 5.77 | 0.1647 | 0.6528 | 0.877 | 653.1 | 1.033e-05 |
| 6 | 12 | [16, 24) | 1, 3 | 736 × 5,825 | independent | – | no | 53, 54 | 5.62 | 0.1704 | 0.6736 | 1.000 | 653.1 | 1.188e-05 |
| 6 | 12 | [16, 24) | 1, 3 | 736 × 5,825 | shared | 0 | no | 53, 53 | 5.56 | 0.1415 | 0.5866 | 1.148 | 653.1 | 1.124e-05 |
| 6 | 12 | [16, 24) | 2 | 1,472 × 11,650 | independent | – | no | 109 | 11.44 | 0.6479 | 2.5278 | 1.000 | 776.7 | 1.188e-05 |
| 6 | 12 | [16, 24) | 2 | 1,472 × 11,650 | shared | 0 | no | 112 | 11.76 | 0.3684 | 1.0807 | 2.339 | 776.7 | 1.031e-05 |
| 10 | 31 | [32, 33) | 0, 4 | 923 × 921 | independent | – | no | D, D | 13.60 | 0.0945 | 0.3652 | 1.000 | 620.8 | 0 |
| 10 | 31 | [32, 33) | 0, 4 | 923 × 921 | shared | 51 | yes | D, D | 13.60 | 0.1737 | 0.6656 | 0.549 | 620.8 | 0 |
| 10 | 31 | [32, 33) | 1, 3 | 923 × 921 | independent | – | no | D, D | 13.60 | 0.1357 | 0.5251 | 1.000 | 620.8 | 0 |
| 10 | 31 | [32, 33) | 1, 3 | 923 × 921 | shared | 51 | yes | D, D | 13.60 | 0.1293 | 0.5114 | 1.027 | 620.8 | 0 |
| 10 | 31 | [32, 33) | 2 | 1,846 × 1,842 | independent | – | no | D | 27.20 | 0.2989 | 1.1726 | 1.000 | 620.8 | 0 |
| 10 | 31 | [32, 33) | 2 | 1,846 × 1,842 | shared | 102 | yes | D | 27.20 | 0.3699 | 1.4544 | 0.806 | 620.8 | 0 |
| 10 | 31 | [32, 38) | 0, 4 | 923 × 5,521 | independent | – | no | 551, 552 | 56.86 | 2.3846 | 7.6056 | 1.000 | 928.9 | 9.192e-06 |
| 10 | 31 | [32, 38) | 0, 4 | 923 × 5,521 | shared | 51 | no | 584, 584 | 60.21 | 1.2061 | 3.6795 | 2.067 | 928.9 | 7.73e-06 |
| 10 | 31 | [32, 38) | 1, 3 | 923 × 5,521 | independent | – | no | 551, 550 | 56.76 | 1.9797 | 6.3073 | 1.000 | 928.9 | 9.171e-06 |
| 10 | 31 | [32, 38) | 1, 3 | 923 × 5,521 | shared | 51 | no | 583, 583 | 60.11 | 0.7646 | 2.4681 | 2.556 | 928.9 | 7.79e-06 |
| 10 | 31 | [32, 38) | 2 | 1,846 × 11,042 | independent | – | no | 1101 | 113.52 | 6.8059 | 21.8249 | 1.000 | 1107.0 | 9.217e-06 |
| 10 | 31 | [32, 38) | 2 | 1,846 × 11,042 | shared | 102 | no | 1169 | 120.53 | 1.9247 | 5.5709 | 3.918 | 1105.1 | 7.771e-06 |
| 10 | 27 | [32, 44) | 0, 4 | 924 × 11,043 | independent | – | no | 107, 106 | 20.39 | 0.5548 | 2.0946 | 1.000 | 1285.5 | 1.232e-05 |
| 10 | 27 | [32, 44) | 0, 4 | 924 × 11,043 | shared | 0 | no | 107, 107 | 20.49 | 0.4136 | 1.4656 | 1.429 | 1285.5 | 1.176e-05 |
| 10 | 27 | [32, 44) | 1, 3 | 924 × 11,043 | independent | – | no | 106, 105 | 20.20 | 0.6500 | 2.6011 | 1.000 | 1285.5 | 1.213e-05 |
| 10 | 27 | [32, 44) | 1, 3 | 924 × 11,043 | shared | 0 | no | 106, 106 | 20.30 | 0.6152 | 2.1653 | 1.201 | 1285.5 | 1.115e-05 |
| 10 | 27 | [32, 44) | 2 | 1,848 × 22,086 | independent | – | no | 214 | 40.98 | 1.4655 | 5.4598 | 1.000 | 1754.1 | 1.175e-05 |
| 10 | 27 | [32, 44) | 2 | 1,848 × 22,086 | shared | 0 | no | 215 | 41.17 | 1.4801 | 4.3427 | 1.257 | 1754.1 | 1.105e-05 |

## Repeat in tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4
(
  python -m checks.parity_trial 4 1 --offset -1 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 4 4 --offset -3 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 4 8 --offset -1 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 6 4 --offset -1 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 6 8 --offset -4 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 10 1 --offset -1 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 10 6 --offset -1 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
  python -m checks.parity_trial 10 12 --offset -5 --cycles 2 --threads 4 --tolerance 3e-05 --groups all || exit
) >results/parity_sweeps.jsonl
python -m checks.parity_report results/parity_sweeps.jsonl
~~~
