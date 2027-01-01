# From a job file to GRIM

Read the [example](../examples/band.json) as shipped. The plate carries a resistive sheet interpolated from [a table](../examples/resistance.csv). Run the public command entry in a fresh interpreter for each case. Read every completed file through GRIM’s `RcsGrid.load` and through the standalone reader. Check the complete complex field, conventions, axis order and linear radar cross section.

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Time covers CLI entry through committing the output, excluding imports and the two reader checks. MiB is process peak resident memory including the checks. Direct and joint use the survey mesh at the highest frequency. Direct disables both kinds of interpolation. Joint is the unmodified job. Standard and fine solve every look directly on their respective band meshes at nine evenly spaced frequencies including both endpoints.

The plan took 1.37 s at 76.6 MiB. It predicted 75.23 s before frequency savings and 109.5 MiB. The joint run took 30.36% of the measured direct time (3.29× speed ratio).

| Job | Currents | Meshes | Solved frequencies | Requested | s | MiB | File bytes | Residual |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 1,504 | 1 | 65 | 65 | 26.113 | 93.1 | 1,880,191 | 7.363e-15 |
| joint | 1,504 | 1 | 21 | 65 | 7.928 | 87.3 | 1,803,259 | 6.771e-15 |
| standard | 3,224 | 1 | 9 | 9 | 8.237 | 122.1 | 268,043 | 1.012e-14 |
| fine | 7,120 | 1 | 9 | 9 | 26.231 | 290.7 | 268,843 | 1.629e-14 |

## Compare the complex grids

Each row uses the frequencies of the second grid, both transmitters and both receivers. Set the floor 40 dB below the joint control peak at each frequency. Weaker samples exclude control magnitudes below 10⁻¹² times peak, scored as zeros in meters. ΔF is maximum complex change over peak. The first pair isolates interpolation error. The other rows measure sensitivity to discretization. There is no independent truth for this plate. Read [every change over 1 dB](band_misses.csv) outside numerical zeros.

| Test | Control | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Zeros | Leak m | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| joint | direct | 92,560 | 100.000% | 0 | 4.8133e-09 | 0 | 0 | 0 | 1040 | 2.14e-17 | 1.248e-10 |
| direct | standard | 12,816 | 100.000% | 0 | 0.38024 | 0 | 0 | 0 | 144 | 1.79e-17 | 0.0105 |
| direct | fine | 12,816 | 100.000% | 0 | 0.81784 | 0 | 0 | 0 | 144 | 1.79e-17 | 0.01871 |
| joint | fine | 12,816 | 100.000% | 0 | 0.81784 | 0 | 0 | 0 | 144 | 2.14e-17 | 0.01871 |
| standard | fine | 12,816 | 100.000% | 0 | 0.4376 | 0 | 0 | 0 | 144 | 2.72e-17 | 0.009053 |

## Warnings and reproducibility

No solver alerts.

Repeat in tools/FULL_WAVE in the GRIM checkout. To regenerate the tables alone omit `--collect` in the last command. Use `python -m fullwave examples/band.json` outside the test harness to create just the joint result.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for mode in plan direct joint standard fine; do
  python -m checks.band_example "$mode" || exit
done >results/band_example.jsonl
python -m checks.band_example_report --collect
~~~
