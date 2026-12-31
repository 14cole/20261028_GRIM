# Partly separated source intervals

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One BLAS thread and one native worker, sharing the CPU with a large impedance sweep. MiB is process peak RSS. Wall times include contention. Use per-process CPU times to compare work on the same strip. All fixtures here are the 100 inch assembly rocket with PEC or a 100 + 15j ohm skin.

## Pilot on the 10 GHz survey mesh

Sample every eighth strip plus extra strips around the middle and the last one. This overweights the difficult interval at the middle of the body. At each strip predict the number of pairs that will be integrated, in millions. Full counts the raw rectangle before sampling, with the lower half omitted for impedance. Whole tries groups of separated intervals. Split also tries dropping one, two or three quarters of an interval at the near end. Only the retained portion is interpolated. Include costs for the training and held-out columns and for complete control rows. A failed pilot increases cost. The pilot omits the subsequent full-row error test, the extra geometric and memory checks and all compression. Its seconds cover the pilot only, excluding common setup. The 16,000-column cutoff here is deliberately permissive.

| Skin | Currents | Leaf cap | Sampled strips | Full M | Whole M | Split M | Reduction | Max held column | Pilot CPU s | Pilot wall s | MiB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | 237204 | 1280 | 12 | 1349.69 | 945.00 | 808.57 | 14.44% | 9.39e-06 | 26.07 | 125.08 | 272.8 |
| loaded | 474408 | 2048 | 12 | 2706.00 | 1871.77 | 1520.26 | 18.78% | 1e-05 | 89.43 | 259.40 | 381.9 |

## Direct and split on one complete block

Take a test strip beside the middle and the entire opposite half of the survey mesh. Integrate every physical column for the direct control. Attempt one split for the second pass. Compare each after ordinary compression against the uncompressed sector array from direct integration (complex64). Report the worst relative Frobenius norm over sectors. Also compare the interpolated sector arrays before compression and check the residual projection on the same control rows. The reciprocal path integrates control rows separately in the full solve. Both methods share the process peak, which also includes storage of the control. CPU and wall times exclude the common mesh, setup and independent comparison.

| Skin | GHz | Strip | Pass | Million integrated | Far rank | CPU s | Wall s | MiB | Interpolation | After compression | Projection |
|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | 6 | 15 | direct | 17.553 | 0 | 10.212 | 46.917 | 852.9 | − | 3.13e-06 | − |
| pec | 6 | 15 | trial | 9.254 | 111 | 8.608 | 32.003 | 852.9 | 9.14e-08 | 3.17e-06 | 1.75e-16 |
| pec | 6 | 16 | direct | 17.831 | 0 | 9.291 | 12.293 | 890.1 | − | 4.21e-06 | − |
| pec | 6 | 16 | trial | 11.254 | 164 | 7.075 | 10.912 | 890.1 | 3.98e-07 | 4.22e-06 | 1.54e-16 |
| pec | 4 | 3 | direct | 11.423 | 0 | 6.693 | 8.914 | 491.8 | − | 3.98e-06 | − |
| pec | 4 | 3 | trial | 5.369 | 126 | 5.181 | 39.054 | 491.8 | 8.28e-08 | 3.94e-06 | 2.68e-16 |
| loaded | 6 | 15 | direct | 70.211 | 0 | 47.319 | 145.642 | 2402.1 | − | 3.3e-06 | − |
| loaded | 6 | 15 | trial | 32.749 | 186 | 42.790 | 198.630 | 2402.1 | 8.19e-08 | 3.3e-06 | − |

All four blocks took less process CPU time with the split. Wall time increased in two cases. The largest intervals show the largest absolute savings. Keep this enabled only for wide siblings in the optional axial and symmetric paths. Production requires at least 32,000 physical columns in the sibling and a gap of at least 2.5 wavelengths to the interpolated portion. The savings on these selected blocks cannot be applied to the whole solve.

## Whole sweep check

At 1.5 GHz lower the split threshold to a single column in the test harness. Use the same spacing, rim refinement, 512-current leaves and other settings. Compare the original run with the finer control from [EDGES.md](EDGES.md). Compare the split run directly with the original run. Score VV and HH through 40 dB below the reference peak, and report the weaker points separately. This checks the effect of changing the algorithm on a fixed mesh.

| Pass | Reference | Splits | Integrated M | Wall s | MiB | Projected residual | Worst dB | Weak worst dB | Peak-normalized field change |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | Finer | 0 | 26.836 | 110.55 | 393.2 | 3.95e-06 | 1.3212 | 1.1457 | 0.004359 |
| Split | Original | 5 | 23.466 | 328.83 | 383.4 | 3.81e-06 | 5.0681e-05 | 3.4791e-05 | 1.737e-07 |

The original sweep timed these parts of each factor. Times are in seconds within that same process. The largest sector runs last. Join times include solving for the low-rank coupling and factoring the small correction.

| Size | Dense subtrees | Largest dense | Joins | Largest rank | Combine | Expand | LU | Join | Transfer | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1637 | 3 | 879 | 2 | 97 | 0.0629 | 0.0260 | 0.1819 | 0.0572 | 0.0001 | 0.3281 |
| 1795 | 3 | 917 | 2 | 125 | 0.1017 | 0.0201 | 0.0993 | 0.0837 | 0.0001 | 0.3049 |
| 1841 | 4 | 481 | 3 | 194 | 0.1327 | 0.0055 | 0.0316 | 0.1084 | 0.0001 | 0.2784 |
| 1999 | 5 | 500 | 4 | 186 | 0.0981 | 0.0035 | 0.1125 | 0.1742 | 0.0001 | 0.3885 |
| 3636 | 6 | 941 | 5 | 374 | 1.3278 | 0.0082 | 0.4316 | 1.8881 | 0.0002 | 3.6560 |

## Reproduce

Generate the 1.5 GHz fine control with the command for control in EDGES.md first. Use the checkout and fixture setup from [ROCKET.md](ROCKET.md).

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m checks.split_cost >results/split_pec.jsonl
python -m checks.split_cost --kind loaded --leaf 2048 >results/split_loaded.jsonl
for args in '--ghz 6' '--ghz 6 --index 0' '--ghz 4' '--ghz 6 --kind loaded --leaf 2048'; do
  python -m checks.split_trial $args || exit 1
done >results/split_blocks.jsonl
python -m checks.split_control 0 rocket 1.5 --options '{"threads": 1, "fin_refine": true, "algorithm": "axial", "leaf_size": 512}' --save scratch/profile-rocket-1.5.npy --compare scratch/edge-control-rocket-1.5.npy >results/profile_1.5.jsonl
python -m checks.split_control 1 rocket 1.5 --options '{"threads": 1, "fin_refine": true, "algorithm": "axial", "leaf_size": 512}' --save scratch/split-rocket-1.5.npy --compare scratch/profile-rocket-1.5.npy >results/split_1.5.jsonl
python -m checks.split_report
```
