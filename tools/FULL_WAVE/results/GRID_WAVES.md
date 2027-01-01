# Choosing an internal wavelength for a spatial material file

A uniform high-index dielectric supplied on a grid used to be
sized using its magnetic constant alone. On the translated sphere
that left 136 samples over 3 dB, even with a final relative
residual of 1.97e-07. The two-grid comparison
flagged 136 of those samples. Exact reduction
to the scalar boundary problem took the worst error from 13.139
to 0.70759 dB. See also the [constant tensor trial](HIGH_CONTRAST.md).

The header control skips file-based wavelength planning and reduction.
Automatic sizing checks all supporting knots after memory admission.
Only a fully covered, exactly uniform scalar law can be reduced here.
The radial case stores both varying tensors. The warped case maps
a uniform lossy virtual sphere to full tensors with off-diagonal
entries. Graded uses a varying scalar permittivity. The comparison
includes trilinear interpolation error relative to the continuous
laws, triangulation and field discretization.

## Forecast before solving

The index column is the bound used for sizing, with an asterisk
if any property is omitted. Sizes are cells along one axis of the
cube, from first to last grid, or total surface currents. Bytes
are the maximum planned over stages and time is the sum. These
estimates can miss the iteration count or processor contention.

| case | policy | k₀a | index | size | planned s | planned MiB |
|---|---|---:|---:|---|---:|---:|
| uniform | header | 2.3 | 1.0247 * | 19 → 31 | 11.02 | 318.5 |
| uniform | auto | 2.3 | surface | 6336 | 20.92 | 460.8 |
| radial | header | 1.85 | 1.0000 * | 16 → 26 | 7.06 | 249.0 |
| radial | auto | 1.85 | 1.9468 | 28 → 45 | 34.81 | 731.6 |
| warped | header | 1.42 | 1.0000 * | 16 → 26 | 6.60 | 249.0 |
| warped | auto | 1.42 | 2.4632 | 27 → 44 | 38.94 | 692.3 |
| graded | header | 2.14 | 1.0000 * | 17 → 28 | 7.66 | 262.4 |
| graded | auto | 2.14 | 2.0815 | 35 → 56 | 102.05 | 1281.0 |

## Measured fields

Linux, AMD EPYC 9V74 80-Core Processor, one core, NumPy 2.3.5, SciPy 1.17.0.
A separate job shared the host. Wall and CPU seconds cover the
call to solve, including file reads. Peak RSS is process-wide.
Illumination at (23.0, 17.0) degrees, 24 azimuths, 7 elevations,
both incident and receive polarizations. Use the peak magnitude of
the independent sphere solution across all channels. Report samples
within 40 dB of it first and weaker samples after the slash.
Exclude exact nulls below 1e−12 of peak and report their largest
leakage separately. Empty groups have a dash. A quiet miss is
over 3 dB without a local change flag. A dash means no second grid.
See [every signed miss over 1 dB](grid_misses.csv).

| case | policy | samples | % within 1 dB above floor | worst dB | over 3 dB | quiet misses | wall s | CPU s | peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform | header | 644/0 | 35.40 | 13.139/– | 136/0 | 0/0 | 177.05 | 101.76 | 201.1 |
| uniform | auto | 644/0 | 100.00 | 0.70759/– | 0/0 | – | 22.23 | 10.25 | 254.1 |
| radial | header | 636/8 | 100.00 | 0.75635/0.41653 | 0/0 | 0/0 | 52.23 | 9.54 | 160.0 |
| radial | auto | 636/8 | 100.00 | 0.33077/0.54181 | 0/0 | 0/0 | 155.38 | 40.95 | 409.4 |
| warped | header | 628/16 | 100.00 | 0.14572/0.36582 | 0/0 | 0/0 | 53.45 | 13.11 | 158.9 |
| warped | auto | 628/16 | 100.00 | 0.14884/0.48154 | 0/0 | 0/0 | 88.43 | 38.44 | 407.8 |
| graded | header | 644/0 | 97.98 | 2.1032/– | 0/0 | 0/0 | 69.10 | 12.83 | 122.4 |
| graded | auto | 644/0 | 100.00 | 0.45626/– | 0/0 | 0/0 | 207.10 | 92.87 | 471.2 |

Power is the normalized worst violation for losslessness on the
uniform case and passivity elsewhere. A small value cannot certify
an individual channel. The field error is max |ΔF| / max |F|.

| case | policy | final unknowns | alerts | power | field error | nulls | leakage m |
|---|---|---:|---:|---:|---:|---:|---:|
| uniform | header | 106314 | 6 | 0.000728 | 0.3199 | 28 | 0.007614 |
| uniform | auto | 6336 | 1 | 5.67e-05 | 0.01226 | 28 | 1.521e-05 |
| radial | header | 64320 | 3 | 0 | 0.006264 | 28 | 2.37e-05 |
| radial | auto | 314766 | 1 | 0 | 0.001447 | 28 | 8.978e-06 |
| warped | header | 64320 | 5 | 0 | 0.004148 | 28 | 2.224e-05 |
| warped | auto | 294240 | 3 | 0 | 0.0006444 | 28 | 9.173e-06 |
| graded | header | 40104 | 6 | 0 | 0.02864 | 28 | 0.0005786 |
| graded | auto | 298272 | 4 | 0 | 0.005191 | 28 | 0.0001366 |

## Repeat from the tool directory

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.grid_waves uniform header >results/npz_first.jsonl
nice -n 19 python -m checks.grid_waves uniform auto >results/npz_routed.jsonl
for name in uniform radial warped graded; do
  for p in header auto; do
    nice -n 19 python -m checks.grid_waves "$name" "$p" --plan || exit
  done
done >results/npz_plan.jsonl
for name in radial warped graded; do
  for p in header auto; do
    nice -n 19 python -m checks.grid_waves "$name" "$p" || exit
  done
done >results/npz_fields.jsonl
python -m checks.grid_waves_report --full
```
