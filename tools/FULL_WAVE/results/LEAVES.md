# Packed block LDL transpose

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. All one-thread runs are low priority, concurrent with a large sweep. Times on such a machine are noisy. Each method uses complex single-precision matrix storage. MiB is process peak RSS. It includes Python and the reference data and can carry forward between methods. Factor MB counts only persistent arrays in decimal MB.

## Prepare the matrices

Take one contiguous diagonal block of the largest symmetry sector of the 100 inch assembly rocket on the survey mesh. Loaded is a 100 + 15j ohm surface at 3 GHz. Layer is an explicit 2 mm thick magnetic dielectric at 1.5 GHz as described in [COATING.md](COATING.md). Include the full coupled system over that interval. Report the relative Frobenius norm of A − Aᵀ before averaging. This is a symmetry check. Physical errors are unknown. One worker with one BLAS thread.

| Material | Unknowns | Leaf | Wall s | CPU s | MiB | Relative skew |
|:---|---:|---:|---:|---:|---:|---:|
| loaded | 49,536 | 3,154 | 64.503 | 17.455 | 361.7 | 7.361e-15 |
| layer | 56,844 | 3,626 | 84.366 | 66.274 | 479.8 | 6.061e-12 |

## Fixed matrices and known solutions

Generate 256 independent complex test solutions X and form B = A X in double. Round B to storage precision. After the solve, recompute the original residual in double. Solution and residual columns show the maximum relative 2-norm over all right-hand sides. Time the setup and all 256 solutions separately. Exclude copying the shared input, generation and independent scoring. Report medians over alternating forward and reverse passes and the worst errors. LU is the full partial-pivoted factor. SYTRF uses LAPACK on the full array. A number gives the width of the diagonal block in the packed method. Local orders diagonal strengths within groups of four panels and carries out the local pivot calculation in double. The trial without verification disables the final pair of solution checks. A high multiplier or bad pivot can still reject a trial. Verification times include any fallback to LU.

### Initial one-thread comparisons

| Material | Method | Passes | Setup s | Solve s | Setup CPU s | Solve CPU s | MiB | Factor MB | Fallbacks | Solution | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded | lu | 3 | 1.8919 | 0.6467 | 1.5012 | 0.4672 | 463.3 | 79.59 | 0 | 7.23e-07 | 2.83e-07 |
| loaded | sytrf | 3 | 1.0622 | 1.1123 | 0.8562 | 0.7568 | 463.3 | 79.59 | 0 | 2.96e-06 | 1.66e-06 |
| loaded | 128 | 3 | 1.5198 | 0.8149 | 1.2157 | 0.6673 | 463.3 | 41.40 | 0 | 7.6e-07 | 3.09e-07 |
| loaded | 256 | 3 | 1.4640 | 0.5140 | 1.1441 | 0.4097 | 463.3 | 42.98 | 0 | 8.56e-07 | 3.44e-07 |
| loaded | 512 | 3 | 1.5174 | 0.4925 | 1.2146 | 0.3940 | 463.3 | 46.12 | 0 | 8.04e-07 | 3.1e-07 |
| layer | lu | 1 | 2.6770 | 0.8020 | 2.1774 | 0.6347 | 521.5 | 105.20 | 0 | 1.25e-05 | 1.4e-06 |
| layer | 256 | 1 | 3.2812 | 0.6196 | 2.7020 | 0.5873 | 578.6 | 56.28 | 0 | 2.8e-05 | 5.69e-06 |
| layer | 128 | 1 | 1.6177 | 0.6199 | 1.4612 | 0.5221 | 578.6 | 54.45 | 0 | 2.97e-05 | 5.92e-06 |
| layer | 512 | 1 | 1.7341 | 0.3683 | 1.6320 | 0.3682 | 582.1 | 59.95 | 0 | 2.71e-05 | 5.02e-06 |

### One thread with stability checks

| Material | Method | Passes | Setup s | Solve s | Setup CPU s | Solve CPU s | MiB | Factor MB | Fallbacks | Solution | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded | lu | 3 | 1.9837 | 0.4881 | 1.5467 | 0.3827 | 460.2 | 79.59 | 0 | 7.23e-07 | 2.83e-07 |
| loaded | 256 | 3 | 1.5270 | 0.4919 | 1.2186 | 0.3868 | 460.2 | 42.98 | 0 | 8.56e-07 | 3.44e-07 |
| layer | lu | 3 | 2.0941 | 0.4214 | 1.8878 | 0.4047 | 524.8 | 105.20 | 0 | 1.25e-05 | 1.4e-06 |
| layer | 256 | 3 | 4.7432 | 0.5130 | 3.9354 | 0.4190 | 524.8 | 105.20 | 3 | 1.25e-05 | 1.4e-06 |
| layer | lu | 3 | 2.2058 | 0.5614 | 1.9130 | 0.5610 | 580.5 | 105.20 | 0 | 1.25e-05 | 1.4e-06 |
| layer | local256 | 3 | 2.5479 | 0.5665 | 2.2360 | 0.4431 | 580.5 | 56.31 | 0 | 1e-05 | 2.33e-06 |

## Static pivots on the dielectric layer

One thread, one run each on the 3626-current diagonal. All methods use 256-wide panels. The setup includes picking the order or scaling. Reverse flips the order of all currents. Diagonal ranks them by decreasing diagonal magnitude. Strength divides this by column norm. Local sorts by magnitude within groups of four panels. Odd separates the two parities of the index. Random uses a fixed permutation. Equilibrate divides by the square roots of diagonal magnitudes on both sides. Binary rounds these scales to powers of two. Mixed uses double precision for the small pivot blocks and their triangular solves. Growth is the largest absolute multiplier outside a pivot block. No solution is scored if that value exceeds 12. These experiments bypass the final check to measure uncorrected errors.

| Order | Arithmetic | Setup s | Solve s | Setup CPU s | Solve CPU s | MiB | Growth | Solution | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| natural | single | 3.0481 | 0.6236 | 2.5220 | 0.5359 | 578.1 | 10.3 | 2.8e-05 | 5.69e-06 |
| reverse | single | 1.7920 | 0.7342 | 1.7083 | 0.6826 | 578.3 | 6.84 | 3.25e-05 | 5.69e-06 |
| diagonal | single | 5.6585 | – | 2.8625 | – | 578.3 | rejected | – | – |
| equilibrate | single | 2.9838 | 0.7819 | 2.3378 | 0.6402 | 578.4 | 5.62 | 2.58e-05 | 5.86e-06 |
| binary | single | 1.8534 | 0.7004 | 1.7239 | 0.6871 | 578.4 | 6.64 | 2.71e-05 | 5.84e-06 |
| strength | single | 2.8280 | 0.6821 | 2.1155 | 0.5255 | 578.4 | 11.3 | 2e-05 | 4.97e-06 |
| local | single | 2.8874 | 0.7660 | 2.1126 | 0.4554 | 578.4 | 10.3 | 1.56e-05 | 3.16e-06 |
| odd | single | 1.3874 | – | 1.2522 | – | 578.4 | rejected | – | – |
| random | single | 2.8172 | 0.5323 | 2.4526 | 0.4279 | 578.4 | 10.4 | 4.58e-05 | 9.36e-06 |
| natural | mixed | 1.7708 | 0.4231 | 1.6507 | 0.4226 | 582.3 | 10.3 | 1.84e-05 | 4.01e-06 |
| local | mixed | 1.8320 | 0.3981 | 1.7456 | 0.3977 | 582.4 | 10.3 | 1e-05 | 2.33e-06 |

With natural order the layer exceeded the single-precision residual tolerance and fell back to ordinary LU. The local mixed trial passed and retained about half the storage. Keep the stability and workspace checks. The examples cover one leaf per material. They cannot establish unconditional stability or whole-sweep time savings.

## Reproduce from tools/FULL_WAVE

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.leaf_data >results/leaf_loaded.jsonl
nice -n 15 python -m checks.leaf_data --kind layer --ghz 1.5 --index 1 --output leaf-layer.npy >results/leaf_layer.jsonl
nice -n 15 python -m checks.leaf_trial scratch/leaf.npy --cycles 3 >results/leaf_first.jsonl
nice -n 15 python -m checks.leaf_trial scratch/leaf.npy --cycles 3 --methods lu 256 --verify >results/leaf_verify.jsonl
nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --cycles 1 --methods lu 256 128 512 >results/leaf_rawlayer.jsonl
nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --cycles 3 --methods lu 256 --verify >results/leaf_layerverify.jsonl
nice -n 15 python -m checks.leaf_order scratch/leaf-layer.npy >results/leaf_order.jsonl
nice -n 15 python -m checks.leaf_mixed scratch/leaf-layer.npy >results/leaf_mixed.jsonl
nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --methods lu local256 --cycles 3 --verify >results/leaf_local.jsonl
python -m unittest checks.test_reciprocal_leaf checks.test_blocked checks.test_symmetric checks.test_factor_store checks.test_axial checks.test_hierarchy checks.test_pack_solver checks.test_disk
python -m checks.leaf_report
```
