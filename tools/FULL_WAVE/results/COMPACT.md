# Projected strips in a complete sweep

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. The 100 inch assembly rocket, 360 directions in the equatorial plane at the survey spacing. The loaded skin is 100 + 15j ohms. Timings are wall times. MiB is peak RSS per process. Blocks are intermediate compressed strip storage in decimal MB, in RAM for PEC and on disk for the loaded case. Factor bytes sum all final factors even if they are used sequentially. The three runs include assembly and all polarizations. Some short checks and builds, including the QR check on the loaded case, shared the CPU. Use the timings to identify tradeoffs. This comparison also spans changes in processor dispatch and scratch management.

The reference for PEC is the earlier axial method. For the loaded case it is the dense method. These are differences on the same discretization in VV and HH, split at 40 dB down from the reference peak. The error against physical truth is unknown.

| Skin | GHz | Old blocks MB | New blocks MB | Old factors MB | New factors MB | s | MiB | Compress s | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PEC | 3 | 340.04 | 254.73 | 285.10 | 282.92 | 60.73 | 873.1 | 14.58 | 0.00024853 | 0.00059075 | 4.85e-07 |
| PEC | 4 | 671.59 | 525.65 | 569.06 | 566.32 | 100.20 | 1411.7 | 15.79 | 0.00019423 | 0.00093397 | 2.604e-07 |
| Loaded | 3 | 754.81 | 537.97 | 732.58 | 732.70 | 158.88 | 957.9 | 30.65 | 0.00032246 | 0.0021389 | 4.306e-07 |

## Alternating BLAS libraries

Use four actual strips of shape 774 × 3096 from the largest 3 GHz symmetry matrix. Alternate the order of the two methods over four rounds in each fresh process. Both use SciPy for the initial sketches and orthogonalization. Mixed reconstructs the strips with NumPy. Shared uses SciPy for that product too. The Linux wheels on this machine loaded two separate copies of OpenBLAS. Timings include the full residual and the reconstruction. MiB includes loading the saved dense calibration case. Compare the reconstructed matrix to the original in single precision, with the worst relative Frobenius discrepancy over all strips.

| Threads | Method | Median s | Min s | Max s | Median CPU s | MiB | Worst relative |
|---:|:---|---:|---:|---:|---:|---:|---:|
| 1 | mixed | 0.7136 | 0.5302 | 0.9378 | 0.7077 | 746.1 | 3.443e-06 |
| 1 | shared | 0.5919 | 0.4786 | 0.6427 | 0.5913 | 746.1 | 3.443e-06 |
| 2 | mixed | 0.7986 | 0.6176 | 0.9151 | 2.0093 | 746.6 | 3.452e-06 |
| 2 | shared | 0.6055 | 0.4851 | 0.6443 | 1.2623 | 746.6 | 3.452e-06 |
| 4 | mixed | 0.9262 | 0.8144 | 3.3727 | 3.5826 | 746.2 | 3.452e-06 |
| 4 | shared | 0.4298 | 0.3120 | 0.8307 | 1.7100 | 746.2 | 3.452e-06 |

## Repeat

Generate the original axial fields and the dense loaded solution first. The saved strip calibration uses a separate axial order. Use the original run labels in results/ax_trials.jsonl and results/loaded_symmetric.jsonl for the initial storage sizes. Use e17205d for ax, 5920606 for loaded dense, 4864bee for loaded symmetric and 28a89d9 for compact. For other revisions expect timing and roundoff changes. Run from tools/FULL_WAVE.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
mkdir -p scratch
python -m checks.rocket_suite run ax --options '{"quality":"survey","algorithm":"axial"}' --ghz 1.5 3 4 --reference none > results/ax_trials.jsonl
python -m checks.coated_suite loaded dense --ghz 1.5 3 --options '{"algorithm":"dense"}' > results/loaded_dense.jsonl
python -m checks.coated_suite loaded symmetric --ghz 1.5 3 --reference dense --options '{"scratch_dir":"scratch","cache_waves":true}' > results/loaded_symmetric.jsonl
python -m checks.rocket_suite run compact --options '{"quality":"survey","algorithm":"axial","angular_interpolation":false}' --ghz 3 4 --reference ax > results/compact_pec.jsonl
python -m checks.coated_suite loaded compact --ghz 3 --reference dense --options '{"scratch_dir":"scratch","cache_waves":true,"angular_interpolation":false}' > results/compact_loaded.jsonl
python -m checks.factor_trial --ghz 3 --prepare
for n in 1 2 4; do
  OPENBLAS_NUM_THREADS=$n OMP_NUM_THREADS=$n python -m checks.thread_trial
done > results/thread_trial.jsonl
python -m checks.compact_report
~~~
