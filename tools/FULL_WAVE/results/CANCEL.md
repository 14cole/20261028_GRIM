# Cancellation inside range compression

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota shared with other jobs. One worker and one BLAS thread. Use the physical impedance matrices in [STACKS.md](STACKS.md). Measure from just before entering the compression to return. The callback never requests an actual stop here. Record the longest interval between checks, including the time to the first check and after the last. Use the median time and median longest interval across repeats. Also include the maximum wall interval over any pass. Waiting on CPU scheduling affects all the wall times. These timings cannot bound interruption latency on a different system or in a different stage.

After compressing each matrix, recompute its complete lifted relative Frobenius error in double precision on the first pass. The measured compression times exclude that check, file loading and construction of the common input. MiB is the largest process peak including those steps. The range tolerance is 1.5e−6. The original runs one full projection and update per iteration. The revised path limits each of these products to about 320 or 640 million complex multiply-adds per call and checks for a stop before each call.

| GHz | Quarter | Path | Passes | Rank | Lifted error | MiB | CPU s | Wall s | Polls | Longest CPU s | Longest wall s | Max wall gap s |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 3 | Original | 3 | 526 | 1.062e-06 | 274.8 | 2.510 | 5.435 | 6 | 0.681 | 1.191 | 10.909 |
| 4 | 3 | 320 M | 3 | 526 | 1.062e-06 | 271.0 | 2.600 | 8.507 | 42 | 0.248 | 0.902 | 0.987 |
| 4 | 3 | 640 M | 3 | 526 | 1.062e-06 | 274.0 | 2.034 | 8.875 | 30 | 0.243 | 0.966 | 1.647 |
| 6 | 0 | Original | 3 | 163 | 1.001e-06 | 438.3 | 2.038 | 4.609 | 2 | 1.067 | 2.447 | 2.859 |
| 6 | 0 | 320 M | 3 | 163 | 1.001e-06 | 425.6 | 1.816 | 2.417 | 26 | 0.181 | 0.225 | 1.824 |
| 6 | 0 | 640 M | 3 | 163 | 1.001e-06 | 428.8 | 1.630 | 2.139 | 14 | 0.176 | 0.295 | 0.783 |
| 6 | 3 | Original | 1 | 846 | 1.048e-06 | 1085.2 | 16.983 | 23.304 | 9 | 2.776 | 3.977 | 3.977 |
| 6 | 3 | 320 M | 1 | 846 | 1.048e-06 | 1071.1 | 20.536 | 34.062 | 261 | 0.311 | 0.662 | 0.662 |
| 6 | 3 | 640 M | 1 | 846 | 1.048e-06 | 1072.5 | 18.902 | 39.478 | 135 | 0.341 | 2.562 | 2.562 |

The last group uses only one pass per method. The purpose is to find periods without a cancellation check. Single-pass differences in elapsed time are especially sensitive to this machine’s other workloads. A unit test interrupts a projection between panels and checks both the computed prefix and untouched remainder. Use 640 M for the range projections. It took fewer CPU seconds than 320 M in these trials while keeping the longest measured CPU interval below 0.35 s on the largest stack. The largest stack still took more CPU time with either panel setting than without panels.

## Reproduce

Use the checkout setup from ROCKET.md. The first two commands save the common input matrices. Skip them if those files already exist.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m checks.stack_data
python -m checks.stack_data --ghz 6 --tag stack6
for work in 0 320000000; do
  for path in scratch/stack-3.npz scratch/stack6-0.npz; do
    python -m checks.stopwatch "$path" --work "$work" || exit 1
  done >"results/cancel_$work.jsonl"
done
for work in 0 320000000; do
  python -m checks.stopwatch scratch/stack6-3.npz --work "$work" --cycles 1 || exit 1
done >results/cancel_large.jsonl
for path in scratch/stack-3.npz scratch/stack6-0.npz scratch/stack6-3.npz; do
  cycles=3; if [ "$path" = "scratch/stack6-3.npz" ]; then cycles=1; fi
  python -m checks.stopwatch "$path" --work 640000000 --cycles "$cycles" || exit 1
done >results/cancel_640000000.jsonl
python -m checks.stopwatch_report
python -m unittest checks.test_blocked checks.test_hierarchy checks.test_symmetric checks.test_factor_store
```
