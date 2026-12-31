# Replaying a full physical symmetry sector

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. Every run starts a fresh process. Use the 100 inch assembly rocket at survey resolution with 100 + 15j Ω. Save the largest D4 sector before recompression or factorization. This includes both electric and magnetic currents, all diagonal and rectangular blocks, the independent projection, transmit vectors and receive rows. Each trial uses these same arrays. Storage for the archive is additional to solver RAM. It is for testing only.

## Freeze and reload

Call the production axial assembly. The time columns include the mesh, all symmetry sectors, source and receive preparation. Exclude file I/O and the following check. Compare the original and reloaded operators on 12 seeded test vectors, first by full products, then by comparing the signed projection with separately integrated rows. Restore error is a relative Frobenius norm. Projection error is the maximum difference in 2-norm relative to the full result in each column. Peak MiB includes verification.

| GHz | All | Sector | Leaf | Input MB | RHS | Wall s | CPU s | MiB | Restore error | Projection error |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 75,024 | 18,756 | 1280 | 584.76 | 128 | 74.087 | 251.078 | 1670.8 | 0 | 4.658e-07 |

## Factorization and solves

Current uses the unchanged solver. The profiled repeat measures cumulative function time with cProfile. Plain omits the protected row interpolant. Adaptive adjusts batch sizes to the observed decay of the projected residual. Tri and svd3 try [column bands](BANDS.md) for sufficiently large wide stacks. The trials still attempt row interpolation first. A rejected band falls back on an intact copy. Quarter first merges four groups of strips when at least eight strips are available. Qsvd uses the same partition with svd3 on the nearest quarter only. See also the [isolated join](CHAIN.md). The size and shape gates can suppress a trial completely. The table after the error checks counts actual attempts.

Total excludes reading inputs, computing the unprojected residual and writing results. Combine, expand, LU and join are portions of factor time. LU includes packed LDLᵀ. Solve includes the independent projection check. MiB is process peak before reopening the source. Factor MB counts only persistent factor arrays.

| GHz | Method | Total s | CPU s | Combine s | Expand s | LU s | Join s | Solve s | Rank | Factor MB | MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 23.938 | 93.761 | 8.148 | 0.200 | 2.669 | 11.938 | 0.981 | 1283 | 627.53 | 933.6 |
| 4 | profile | 17.146 | 67.041 | 3.900 | 0.126 | 1.937 | 10.261 | 0.920 | 1283 | 627.53 | 933.8 |
| 4 | plain | 15.819 | 62.656 | 4.089 | 0.177 | 1.872 | 8.687 | 0.992 | 1283 | 627.53 | 933.6 |
| 4 | adaptive | 21.449 | 84.649 | 6.073 | 0.212 | 1.897 | 12.320 | 0.946 | 1276 | 628.85 | 936.4 |
| 4 | tri | 19.184 | 75.830 | 5.084 | 0.134 | 1.976 | 11.095 | 0.892 | 1283 | 652.57 | 972.4 |
| 4 | svd3 | 16.890 | 66.749 | 4.367 | 0.141 | 1.744 | 9.453 | 1.183 | 1283 | 643.22 | 969.4 |
| 4 | quarter | 14.443 | 57.447 | 3.828 | 0.130 | 1.681 | 7.909 | 0.893 | 1283 | 628.22 | 935.5 |
| 4 | qsvd | 24.173 | 95.054 | 7.020 | 0.227 | 2.463 | 13.546 | 0.912 | 1283 | 628.22 | 935.4 |

## Error on every excitation

Take an evenly spaced subset of the nonzero polarization and lift columns of the 360-look cut after angular symmetry. Check all currents against all stored matrix rows in complex double. Full is the largest relative residual over those columns. Projected uses the independent directly integrated witness rows. Defect is the difference between the two matrix actions under the projection. Normalize each by the norm of the corresponding full weighted right-hand side. The stored input already includes assembly approximations. MiB here includes the second copy used in the checks.

Compare with current using the maximum relative 2-norm change in currents and the change of each complex reaction with its matching receive column. The last two dB columns split the reactions at −40 dB relative to their peak. These are individual sector contributions. They do not determine the RCS without all sectors.

| GHz | Method | Full | Projected | Defect | Δ current | Δ reaction / peak | Worst dB | Weak worst dB | MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.4 |
| 4 | profile | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.8 |
| 4 | plain | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.8 |
| 4 | adaptive | 1.048e-06 | 1.643e-06 | 1.16e-06 | 3.477e-06 | 1.258e-07 | 1.979e-05 | 0.00514 | 1158.3 |
| 4 | tri | 1.29e-06 | 1.799e-06 | 1.16e-06 | 3.063e-06 | 2.978e-08 | 1.124e-05 | 0.0005817 | 1152.5 |
| 4 | svd3 | 1.292e-06 | 1.817e-06 | 1.16e-06 | 3.086e-06 | 2.708e-08 | 8.765e-06 | 0.0004417 | 1153.1 |
| 4 | quarter | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.8 |
| 4 | qsvd | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.7 |

## Operation counts

Rows shows the smallest permitted height for a band trial, and aspect the required ratio of width to height. The two pairs of counts give successful and attempted band and row interpolation calls. A successful local compression does not imply a smaller final rank. The last columns describe the resulting factor tree.

| GHz | Method | Rows | Aspect | Bands | Row interpolation | Dense leaves | Largest leaf | Joins |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | profile | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | plain | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | adaptive | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | tri | 800 | 3 | 1/1 | 0/0 | 12 | 4,738 | 11 |
| 4 | svd3 | 800 | 3 | 1/1 | 0/0 | 12 | 4,738 | 11 |
| 4 | quarter | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | qsvd | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |

## Profile at 4 GHz

Inclusive times overlap for nested calls. Keep the first dozen named solver functions. The profile itself affects run time. The same row above gives its memory and solution checks.

| Module | Function | Calls | Inclusive s | Exclusive s |
|:---|:---|---:|---:|---:|
| hierarchy.py | `factor` | 1 | 16.226 | 0.000 |
| hierarchy.py | `factor` | 23 | 16.225 | 0.001 |
| hierarchy.py | `descendants` | 11 | 11.257 | 0.000 |
| lowrank.py | `__init__` | 11 | 10.261 | 0.002 |
| lowrank.py | `solve` | 34 | 7.032 | 0.021 |
| blocked.py | `product` | 195 | 4.122 | 4.109 |
| blocked.py | `subtract_view` | 450 | 4.009 | 3.995 |
| hierarchy.py | `combine` | 13 | 3.899 | 0.023 |
| lowrank.py | `approximate` | 7 | 3.630 | 0.074 |
| reciprocal.py | `solve` | 9 | 3.438 | 0.007 |
| blocked.py | `subtract` | 652 | 2.891 | 2.888 |
| lowrank.py | `project` | 53 | 2.802 | 2.668 |

## Reproduce from tools/FULL_WAVE

Keep the same ordering within each group to preserve the reference reactions. Omit all but the last command to print the report from the raw data.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m unittest checks.test_tree_data
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128 >results/tree_build4.jsonl
(
  python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label profile --batch 96 --shape 3 --minrows 800 --profile || exit
  python -m checks.tree_replay scratch/tree4.npz plain --label plain --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz adaptive --label adaptive --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz tri --label tri --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz svd3 --label svd3 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz quarter --label quarter --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz qsvd --label qsvd --batch 96 --shape 3 --minrows 800 || exit
) >results/tree4.jsonl
python -m checks.tree_report results/tree4.jsonl --build results/tree_build4.jsonl
~~~
