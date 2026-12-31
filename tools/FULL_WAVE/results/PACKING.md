# Precision of temporary matrix storage

Linux x64, AMD EPYC 9V74 80-Core Processor, one CPU thread on a shared four-core quota. Times are seconds and memory is peak RSS. These trials shared the host with the large impedance calculation. See quantize.jsonl for the raw measurements.

## Effect on a whole sector

The largest 2 GHz survey sector of the 100 inch metal rocket has 2646 rows. Simulate encoding the whole matrix including its diagonal, factor in double and compare 32 independent incident columns to double assembly and LU on exactly the same mesh. Each reaction uses only this sector. Cancellation between sectors or a mesh error could have a far larger effect on the complete RCS. Matrix, current and original-system residual errors are relative Frobenius norms. The dB columns give the largest changes in magnitude through 40 dB down and at weaker points. The first row stores ordinary float32 components. Other rows store one float32 maximum per group of real components. Byte ratios include final padding. Times cover the Python simulation and solve, excluding input. These times do not measure the native encoder.

| Bits | Group | Bytes / float32 | Matrix | Current | Residual | Worst dB | Weaker dB | CPU s | Wall s | MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | − | 1.00000 | 2.61e-08 | 9.59e-08 | 3.74e-08 | 1.599e-06 | 1.03e-06 | 2.579 | 3.245 | 340.8 |
| 16 | 32 | 0.53125 | 3.84e-05 | 0.000174 | 5.62e-05 | 0.0008259 | 0.00182 | 2.614 | 3.218 | 341.4 |
| 16 | 128 | 0.50781 | 7.3e-05 | 0.000288 | 0.000109 | 0.003745 | 0.004233 | 2.486 | 3.130 | 341.5 |
| 18 | 32 | 0.59375 | 9.58e-06 | 3.97e-05 | 1.41e-05 | 0.0003273 | 8.842e-05 | 2.482 | 3.117 | 341.5 |
| 18 | 128 | 0.57031 | 1.82e-05 | 7.83e-05 | 2.72e-05 | 0.0003194 | 0.001361 | 1.724 | 1.831 | 341.8 |
| 20 | 32 | 0.65625 | 2.4e-06 | 9.12e-06 | 3.56e-06 | 0.0002319 | 2.452e-05 | 2.403 | 2.883 | 341.5 |
| 20 | 128 | 0.63282 | 4.56e-06 | 1.79e-05 | 6.84e-06 | 0.0004797 | 0.0001051 | 2.464 | 3.058 | 341.6 |
| 22 | 32 | 0.71875 | 6e-07 | 2.29e-06 | 8.83e-07 | 5.051e-05 | 1.876e-05 | 3.610 | 4.586 | 341.5 |
| 22 | 128 | 0.69532 | 1.14e-06 | 4.41e-06 | 1.71e-06 | 5.793e-05 | 9.301e-05 | 2.535 | 3.318 | 341.8 |
| 24 | 32 | 0.78125 | 1.53e-07 | 6.24e-07 | 2.28e-07 | 1.082e-05 | 1.375e-06 | 2.751 | 3.494 | 341.5 |
| 24 | 128 | 0.75782 | 2.87e-07 | 1.16e-06 | 4.33e-07 | 2.037e-05 | 1.803e-05 | 2.662 | 3.204 | 341.6 |

The 16-bit and 18-bit formats approach or exceed a 1e−5 rank tolerance in the matrix alone. Choose 24 bits in groups of 32. This leaves room for additional rounding when combining pieces. Even the 24-bit case changes the matrix more than ordinary single storage. Keep this format optional.

## Complete loaded sweep

The same processor and shared CPU quota. Run the 100 + 15j ohm rocket at 1.5 GHz on the 13,272-current survey mesh with one thread and a 42 MB scratch cap. Each of the 360 looks includes all four polarizations. Peak field difference uses all channels. Split HH and VV magnitude errors at 40 dB down. All table errors use the new double dense reference. The raw solver logs also compare to an older dense run with automatic precision and iterative refinement. Timing here is sensitive to the load from the parallel experiments. Only the storage and error comparisons are informative. These figures do not include mesh error. All compressed runs warn about the low cap before assembly. RAM blocks are the unspilled strips at the end of assembly. MiB is total peak RSS. The file peak includes every type of temporary data. The first pair of compressed runs stored complete diagonal blocks at commit 60d8c05. The control below disables triangular storage on current code. Only the off-diagonal arrays can lose precision. The last pair uses the new automatic triangle layout.

| Solve | Wall s | MiB | File MB | RAM blocks MB | Relative residual | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dense double | 22.19 | 555.2 | 0 | − | 1.74e-15 | reference | reference | reference |
| Ordinary + full | 50.54 | 246.6 | 41.627 | 32.125 | 1.04e-06 | 0.0001261 | 0.0009288 | 3.32e-07 |
| Packed + full | 30.41 | 250.6 | 41.882 | 26.678 | 1.16e-06 | 9.64e-05 | 0.001515 | 2.78e-07 |
| Ordinary + triangle | 59.75 | 249.8 | 41.618 | 15.168 | 1.04e-06 | 0.0001261 | 0.0009288 | 3.32e-07 |
| Packed + triangle | 63.10 | 244.7 | 41.473 | 7.565 | 1.17e-06 | 0.0001 | 0.001232 | 2.83e-07 |

* Packed + full saved 5.191 MB of off-diagonal data (local change ≤ 1.679e-07).
* Ordinary + triangle saved 16.966 MB of redundant entries in diagonal blocks.
* Packed + triangle saved 6.490 MB of off-diagonal data (local change ≤ 1.679e-07) and 18.224 MB of redundant entries in diagonal blocks.
* Without quantization, all complex fields agreed exactly across layouts.

## Reproduce from tools/FULL_WAVE

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m checks.factor_trial --ghz 2 --prepare
for bits in 32 16 18 20 22 24; do
  for group in 32 128; do
    if test "$bits" -eq 32 -a "$group" -eq 128; then continue; fi
    nice -n 15 python -m checks.quantize "$bits" "$group" || exit
  done
done >results/quantize.jsonl
python -m checks.coated_suite loaded dense --ghz 1.5 --options '{"algorithm":"dense"}'
nice -n 15 python -m checks.coated_suite loaded dense64 --threads 1 --ghz 1.5 --reference dense --options '{"algorithm":"dense","precision":"double"}' >results/loaded_dense64.jsonl
for spec in 'ordinary false' 'packed true'; do
  set -- $spec
  nice -n 15 python -m checks.coated_suite loaded "$1" --full-leaves --threads 1 --ghz 1.5 --reference dense --options "{\"scratch_dir\":\"scratch\",\"scratch_gb\":0.042,\"pack_scratch\":$2}" || exit
done >results/loaded_packing.jsonl
for spec in 'triangle false' 'tripack true'; do
  set -- $spec
  nice -n 15 python -m checks.coated_suite loaded "$1" --threads 1 --ghz 1.5 --reference dense --options "{\"scratch_dir\":\"scratch\",\"scratch_gb\":0.042,\"pack_scratch\":$2}" || exit
done >results/loaded_triangle.jsonl
python -m checks.packing_report --score
python -m unittest checks.test_pack checks.test_pack_solver checks.test_triangle
```
