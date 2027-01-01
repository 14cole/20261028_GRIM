# Throughput of the 24-bit scratch format

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, one application thread at low priority sharing the machine with the external resolution study. In-memory native calls only. Exclude input initialization, page warming, file I/O and independent comparison. Wall and process CPU times in milliseconds are medians of the same calls. Measure the peak process RSS through the independent NumPy check in MiB. Compare CPU times due to scheduling differences. This measures a conversion cost in isolation. Savings in a full solve depend on transfer volumes and hardware.

Use seeded float32 data with varying exponents, repeated and zero values and incomplete groups. The ordinary decoder uses the same grouping, preserving the final partial group. The fast path uses AVX2 even on a machine capable of AVX-512. The packed bytes and restored samples must match between versions. The scalar diagnostic sums errors sequentially and vector sums them over four lanes. Error is the relative 2-norm change in the restored components. See [the field checks](PACKING.md) for sensitivity to storing fewer bits.

| MB input | Mode | Calls | Pack wall | Pack CPU | Unpack wall | Unpack CPU | MiB | Error | Stored hash | Decoded hash |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|:---|
| 0.528 | scalar | 31 | 0.4620 | 0.4630 | 0.1198 | 0.1197 | 65.0 | 8.53e-08 | 42c9dd9aa543 | 2190ac9229c5 |
| 0.528 | wide | 31 | 0.1391 | 0.1392 | 0.0486 | 0.0488 | 65.0 | 8.53e-08 | 42c9dd9aa543 | 2190ac9229c5 |
| 4.194 | scalar | 21 | 7.4231 | 7.2008 | 2.7521 | 2.7544 | 79.8 | 8.426e-08 | be88511b9d9a | 701a1b04c749 |
| 4.194 | wide | 21 | 2.3099 | 2.3123 | 1.0709 | 1.0663 | 79.6 | 8.426e-08 | be88511b9d9a | 701a1b04c749 |
| 67.109 | scalar | 5 | 178.3611 | 131.7010 | 53.0398 | 31.5379 | 308.7 | 8.462e-08 | a48ee7785665 | bd5f2a656d08 |
| 67.109 | wide | 5 | 33.5780 | 32.8960 | 14.0509 | 13.6418 | 308.9 | 8.462e-08 | a48ee7785665 | bd5f2a656d08 |

| Components | Pack CPU ratio | Unpack CPU ratio |
|---:|---:|---:|
| 132,023 | 3.326× | 2.455× |
| 1,048,576 | 3.114× | 2.583× |
| 16,777,227 | 4.004× | 2.312× |

## Portability and corruption tests

Compare with a standard-library encoder for every tail size, negative and positive ties, extreme float32 values, unaligned buffers, exact byte guards and the reserved integer. Require rejection of invalid scales and nonfinite inputs. Time covers the Python reference as well. QEMU user-mode figures check dispatch only and include the emulator in peak RSS. The four and eight lane selections both use AVX2 here.

| Machine | Lanes | Values | Wall s | CPU s | MiB | Worst 2-norm error | Stream hash |
|:---|---:|---:|---:|---:|---:|---:|:---|
| native | 8 | 35,646 | 0.0857 | 0.0593 | 11.4 | 5.334e-08 | 2fea9cfdcda6 |
| Nehalem | 2 | 35,646 | 0.8467 | 0.6635 | 46.4 | 5.334e-08 | 2fea9cfdcda6 |
| SandyBridge | 2 | 35,646 | 1.1304 | 0.8509 | 46.6 | 5.334e-08 | 2fea9cfdcda6 |
| Haswell | 4 | 35,646 | 1.2687 | 1.0036 | 46.5 | 5.334e-08 | 2fea9cfdcda6 |

## Repeat on Linux

Use the checked-in library and checks.codec at `785c28d` for the scalar measurements. Use the updated library for wide and emulated runs. Repeat the loop for each version and collect the outputs into results as codec_scalar.jsonl and codec_wide.jsonl. Hashes shown are prefixes of the complete SHA-256 values in those files. Install QEMU as described in [PORTABLE](PORTABLE.md) to reproduce the optional CPU tests.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mode=wide  # use scalar at the earlier revision
(
  nice -n 19 python -m checks.codec $mode --floats 132023 --reps 31 || exit
  nice -n 19 python -m checks.codec $mode --floats 1048576 --reps 21 || exit
  nice -n 19 python -m checks.codec $mode --floats 16777227 --reps 5 || exit
) >results/codec_$mode.jsonl
(
  nice -n 19 python -I -S checks/codec_portable.py || exit
  nice -n 19 qemu-x86_64 -cpu Nehalem "$(command -v python)" -I -S checks/codec_portable.py Nehalem --expect 2 || exit
  nice -n 19 qemu-x86_64 -cpu SandyBridge "$(command -v python)" -I -S checks/codec_portable.py SandyBridge --expect 2 || exit
  nice -n 19 qemu-x86_64 -cpu Haswell "$(command -v python)" -I -S checks/codec_portable.py Haswell --expect 4 || exit
) >results/codec_hosts.jsonl
python -m checks.codec_report
~~~
