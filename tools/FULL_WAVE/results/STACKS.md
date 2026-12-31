# Recompressing the off-diagonal strips

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker and one BLAS thread on a four-core quota shared with a large sweep. Use CPU medians as well as wall time. Memory is process peak RSS in MiB. These are matrix experiments. Field checks still have to exercise the whole solver.

## Freeze the Maxwell matrices

Integrate the survey rocket with 100 + 15j ohms on its surface. Take sector index 2, the largest, and its top right block. Compress the individual strips at relative tolerance 4.5e−6, then save the factors. Quarter 0 contains the far end of the block. Quarter 3 is closest to the adjacent diagonal and contains the difficult interactions. A stack consists of the concatenated right factors. It is shorter than the physical rectangle. Error is the relative Frobenius difference from the freshly integrated rectangle. Times per quarter exclude the common mesh setup. RSS can include the earlier quarter in the same process.

| GHz | Quarter | Unknowns | Physical rows | Stack rows | Columns | Strip ranks | Error | Wall s | MiB |
|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|
| 4 | 0 | 75024 | 2330 | 312 | 9302 | 44, 82, 91, 95 | 3.33e-06 | 14.83 | 351.3 |
| 4 | 3 | 75024 | 2341 | 804 | 9302 | 96, 113, 163, 432 | 3.73e-06 | 14.46 | 401.9 |
| 6 | 0 | 187464 | 5846 | 810 | 23218 | 42, 58, 106, 115, 120, 121, 123, 125 | 3.62e-06 | 147.60 | 804.2 |
| 6 | 3 | 187464 | 5844 | 1894 | 23218 | 115, 114, 125, 145, 179, 208, 280, 728 | 2.56e-06 | 131.32 | 880.3 |

## Recompress the very same input

Each method starts fresh. Median of three passes per process, excluding input, copying the common stack and the independent check. RSS includes those operations. Score the first pass by recomputing the product in double, both as a stack and lifted through the original left factors. Both errors are relative to the input to this stage. The acceptance column uses the internal bound at 1.5e−6. A rejected approximation would never replace the input. A dash means the method declined before returning a candidate. The original range method then has to do the work.

The instrumented range finder (profile) hashes each current residual, projects, updates and checks the remainder. Current uses the original production code. Adaptive extrapolates residual decay. Cache limits the panel size. Pilot and small estimate the rank on an initial sketch. ID uses a single signed hash and pivoted QR. ID32 uses single precision in QR. Striped permutes distinct buckets within a local run of columns. Fast uses that method with single-precision QR. Direct ID and direct omit orthogonalization for the ordinary and striped hashes respectively. Protected keeps both endpoints separate. Checked normalizes the protected interpolant, evaluates every residual column in panels and limits the pivoted QR size. Wider varies its sketch width for the largest case.

### Range profile and panel choices

| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| 4 | 0 | profile | 96 | 109 | 0.2824 | 0.3820 | 120.9 | 1.135e-06 | 1.135e-06 | yes |
| 4 | 0 | current | 96 | 109 | 0.1967 | 0.2354 | 120.9 | 1.135e-06 | 1.135e-06 | yes |
| 4 | 0 | adaptive | 96 | 112 | 0.1833 | 0.1869 | 116.5 | 9.923e-07 | 9.923e-07 | yes |
| 4 | 0 | cache | 96 | 109 | 0.3292 | 0.4104 | 122.7 | 1.135e-06 | 1.135e-06 | yes |
| 4 | 0 | pilot | 96 | 110 | 0.1573 | 0.1573 | 115.9 | 1.179e-06 | 1.179e-06 | yes |
| 4 | 0 | small | 96 | 111 | 0.1770 | 0.2164 | 115.7 | 1.141e-06 | 1.141e-06 | yes |
| 4 | 0 | profile | 48 | 111 | 0.3220 | 0.3986 | 117.8 | 1.09e-06 | 1.09e-06 | yes |
| 4 | 0 | profile | 160 | 117 | 0.1465 | 0.1600 | 119.5 | 9.136e-07 | 9.136e-07 | yes |
| 4 | 3 | profile | 96 | 526 | 1.7122 | 2.1627 | 263.3 | 1.063e-06 | 1.062e-06 | yes |
| 4 | 3 | current | 96 | 526 | 1.8354 | 2.1753 | 263.3 | 1.063e-06 | 1.062e-06 | yes |
| 4 | 3 | adaptive | 96 | 530 | 1.5561 | 1.8541 | 268.3 | 1.021e-06 | 1.021e-06 | yes |
| 4 | 3 | cache | 96 | 526 | 1.9483 | 2.3567 | 257.7 | 1.063e-06 | 1.062e-06 | yes |
| 4 | 3 | pilot | 96 | 588 | 1.6342 | 1.9647 | 280.0 | 1.016e-06 | 1.016e-06 | yes |
| 4 | 3 | small | 96 | 544 | 1.8172 | 2.4052 | 267.2 | 1.028e-06 | 1.028e-06 | yes |
| 4 | 3 | profile | 48 | 521 | 1.7854 | 2.0402 | 255.6 | 1.04e-06 | 1.039e-06 | yes |
| 4 | 3 | profile | 160 | 538 | 1.6123 | 1.8589 | 273.8 | 1.134e-06 | 1.135e-06 | yes |

CPU share for the profile with batch 96, summed over all passes.

* Quarter 0 spent 77.7% projecting and updating.
* Quarter 3 spent 88.3% projecting and updating.

### Ordinary signed hash

| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| 4 | 0 | id | − | 104 | 0.1186 | 0.1380 | 117.4 | 9.393e-07 | 9.393e-07 | yes |
| 4 | 0 | id32 | − | 104 | 0.1070 | 0.1263 | 115.3 | 9.708e-07 | 9.708e-07 | yes |
| 4 | 0 | direct_id | − | 104 | 0.1231 | 0.1698 | 111.9 | 8.641e-07 | 8.641e-07 | yes |
| 4 | 3 | id | − | 477 | 1.2277 | 1.5184 | 250.4 | 0.0001066 | 0.0001066 | no |
| 4 | 3 | id32 | − | 478 | 1.1271 | 1.3712 | 251.5 | 9.917e-05 | 9.917e-05 | no |
| 4 | 3 | direct_id | − | 477 | 0.8183 | 1.0360 | 237.0 | 0.0001066 | 0.0001066 | no |

### Striped and protected sketches

| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| 4 | 0 | striped | − | 104 | 0.1139 | 0.1299 | 117.4 | 9.201e-07 | 9.201e-07 | yes |
| 4 | 0 | fast | − | 104 | 0.1231 | 0.1397 | 115.5 | 9.368e-07 | 9.368e-07 | yes |
| 4 | 0 | direct | − | 104 | 0.1621 | 0.1992 | 112.1 | 8.664e-07 | 8.664e-07 | yes |
| 4 | 0 | protected | − | 103 | 0.0734 | 0.0734 | 117.6 | 1.087e-06 | 1.087e-06 | yes |
| 4 | 3 | striped | − | 509 | 1.3674 | 1.6761 | 254.8 | 8.157e-07 | 8.157e-07 | yes |
| 4 | 3 | fast | − | 510 | 1.5511 | 1.8986 | 255.3 | 8.503e-07 | 8.502e-07 | yes |
| 4 | 3 | direct | − | 509 | 0.9413 | 1.1950 | 241.7 | 6.53e-07 | 6.53e-07 | yes |
| 4 | 3 | protected | − | 507 | 1.4983 | 1.8325 | 254.9 | 9.223e-07 | 9.223e-07 | yes |

### Production candidate and fallback

| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| 4 | 0 | checked | − | 103 | 0.1086 | 0.1280 | 110.6 | 1.087e-06 | 1.087e-06 | yes |
| 4 | 0 | current | 96 | 109 | 0.3355 | 0.3860 | 121.2 | 1.135e-06 | 1.135e-06 | yes |
| 4 | 3 | checked | − | 507 | 1.3113 | 1.6627 | 243.7 | 9.223e-07 | 9.223e-07 | yes |
| 4 | 3 | current | 96 | 526 | 1.6592 | 1.9538 | 263.3 | 1.063e-06 | 1.062e-06 | yes |
| 6 | 0 | checked | − | 151 | 0.9191 | 1.1757 | 383.2 | 1.146e-06 | 1.146e-06 | yes |
| 6 | 0 | current | 96 | 163 | 1.3703 | 2.1905 | 426.8 | 1.002e-06 | 1.001e-06 | yes |
| 6 | 3 | checked | − | − | 0.9929 | 1.2052 | 794.6 | − | − | no |
| 6 | 3 | current | 96 | 846 | 12.9991 | 23.0148 | 1075.8 | 1.049e-06 | 1.048e-06 | yes |

### Increasing the width cap for the hard stack

| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| 6 | 3 | wider | 1280 | 820 | 11.9489 | 16.3005 | 952.9 | 1.346e-06 | 1.346e-06 | yes |
| 6 | 3 | wider | 1600 | 822 | 11.6427 | 14.8472 | 930.0 | 9.935e-07 | 9.934e-07 | yes |

## Reproduce from tools/FULL_WAVE

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.stack_data >results/stack_data.jsonl
nice -n 15 python -m checks.stack_data --ghz 6 --tag stack6 >results/stack_data6.jsonl
compare_stacks() {
  for section in 0 3; do
    for mode in "$@"; do
      nice -n 15 python -m checks.stack_trial scratch/stack-$section.npz $mode --cycles 3 || return
    done
  done
}
compare_stacks profile current adaptive cache pilot small "profile --batch 48" "profile --batch 160" >results/stack_trial.jsonl
compare_stacks id id32 direct_id >results/stack_id.jsonl
compare_stacks striped fast direct protected >results/stack_stripe.jsonl
for tag in stack stack6; do
  for section in 0 3; do
    for mode in checked current; do
      nice -n 15 python -m checks.stack_trial scratch/$tag-$section.npz $mode --cycles 3 || exit
    done
  done
done >results/stack_checked.jsonl
for mode in 1280 1600; do
  nice -n 15 python -m checks.stack_trial scratch/stack6-3.npz wider --batch "$mode" --cycles 3 || exit
done >results/stack_wide.jsonl
python -m checks.stack_report
```
