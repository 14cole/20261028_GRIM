# Volume look symmetries and checked sampling

Linux x64 on AMD EPYC 9V74 80-Core Processor. One worker, one BLAS thread, low priority on a four-core quota shared with other measurements. Wall seconds include contention and the sphere comparison. CPU seconds cover the solver. Peak MiB includes Python. Use a fresh process for each row, 0.70615908 GHz and 8 cells across the largest dimension.

Compare all channels against complete direct solutions on the same grid. This measures angular reuse. The co-polarized sphere series below also measures physical error. All bodies have the same translation in meters (1.3, −0.75, 0.53). See the complex fields in [the controls](orbit_control.jsonl) and [the tests](orbit_fast.jsonl).

* Cube has both electric and magnetic loss. Poles uses a nonmagnetic cube and includes the vertical direction in four polarization frames.
* Turned has a full permittivity tensor on a rectangular solid. Skew also has a permeability gradient. Graded combines that gradient and a diagonal tensor on one elevation cut. Sphere has a faceted boundary and a scalar dielectric.

Direct solves every ray. Sample uses the original shifted periodic grid with additional requested rays. Fold uses only discrete material symmetries. Both combines a periodic grid through the axes and symmetry checks. Solved counts all evaluated directions including extra checks. Multiply by two for right-hand sides.

Compare maximum absolute differences in dB through 40 dB below each control peak and below that threshold. Give the maximum complex change divided by the control peak. For dB only, use a floor of 1e−15 times peak at a null. See [every change above 1 dB](orbit_exceptions.csv).

| Target | Mode | Group | Requested | Solved | Held partners | Wall s | CPU s | MiB | Residual | Worst dB | Weaker dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cube | direct | – | 144 | 144 | 0 | 48.887 | 13.353 | 66.9 | 1.76e-07 | 0 | 0 | 0 |
| cube | sample | – | 144 | 71 | 0 | 44.284 | 11.846 | 66.9 | 1.6e-08 | 2.107e-05 | 0 | 1.703e-07 |
| cube | fold | 48 | 144 | 21 | 2 | 8.110 | 1.963 | 66.8 | 1.76e-07 | 3.4137e-13 | 0 | 1.137e-14 |
| cube | both | 48 | 144 | 13 | 2 | 19.654 | 1.539 | 67.1 | 1.6e-08 | 1.9965e-05 | 0 | 1.703e-07 |
| turned | direct | – | 288 | 288 | 0 | 18.932 | 7.697 | 65.8 | 1.98e-07 | 0 | 0 | 0 |
| turned | sample | – | 288 | 128 | 0 | 18.365 | 4.776 | 65.8 | 1.99e-08 | 3.0995e-05 | 0 | 1.375e-07 |
| turned | fold | 2 | 288 | 146 | 2 | 4.116 | 3.154 | 65.7 | 1.98e-07 | 9.7397e-14 | 0 | 1.616e-14 |
| turned | both | 2 | 288 | 68 | 2 | 3.169 | 2.500 | 66.0 | 1.96e-08 | 3.0994e-05 | 0 | 1.375e-07 |
| graded | direct | – | 144 | 144 | 0 | 54.586 | 7.061 | 66.0 | 1.96e-07 | 0 | 0 | 0 |
| graded | sample | – | 144 | 64 | 0 | 15.908 | 6.298 | 66.3 | 1.99e-08 | 5.8259e-05 | 5.8969e-05 | 2.387e-07 |
| graded | fold | 4 | 144 | 74 | 2 | 6.115 | 4.549 | 65.9 | 1.96e-07 | 4.1466e-14 | 1.1765e-13 | 3.801e-15 |
| graded | both | 4 | 144 | 38 | 2 | 14.105 | 3.113 | 66.0 | 1.93e-08 | 6.4565e-05 | 6.5469e-05 | 2.389e-07 |
| skew | direct | – | 144 | 144 | 0 | 6.983 | 5.500 | 66.1 | 1.99e-07 | 0 | 0 | 0 |
| skew | sample | – | 144 | 62 | 0 | 8.039 | 3.218 | 66.0 | 1.93e-08 | 3.8699e-05 | 0 | 1.713e-07 |
| skew | fold | 1 | 144 | 144 | 0 | 15.779 | 5.992 | 65.7 | 1.99e-07 | 0 | 0 | 0 |
| skew | both | 1 | 144 | 65 | 0 | 16.354 | 3.335 | 66.4 | 1.93e-08 | 3.8377e-05 | 0 | 1.715e-07 |
| sphere | direct | – | 144 | 144 | 0 | 15.225 | 7.335 | 67.9 | 9.26e-08 | 0 | 0 | 0 |
| sphere | sample | – | 144 | 67 | 0 | 9.103 | 2.994 | 67.8 | 5.69e-09 | 3.3763e-07 | 0.00010082 | 5.332e-08 |
| sphere | fold | 24 | 144 | 39 | 2 | 13.507 | 3.501 | 67.8 | 9.26e-08 | 3.8573e-14 | 1.4349e-11 | 1.531e-14 |
| sphere | both | 24 | 144 | 22 | 2 | 2.681 | 0.899 | 68.1 | 5.69e-09 | 3.3763e-07 | 0.00010082 | 5.332e-08 |
| poles | direct | – | 580 | 580 | 0 | 120.104 | 28.233 | 66.4 | 1.99e-07 | 0 | 0 | 0 |
| poles | sample | – | 580 | 272 | 0 | 20.462 | 11.920 | 66.6 | 1.89e-08 | 4.7897e-06 | 0 | 1.178e-07 |
| poles | fold | 48 | 580 | 39 | 2 | 14.023 | 4.180 | 66.7 | 1.99e-07 | 1.4754e-13 | 0 | 1.366e-14 |
| poles | both | 48 | 580 | 17 | 2 | 2.193 | 0.813 | 66.7 | 1.89e-08 | 4.8558e-06 | 0 | 1.185e-07 |

The largest checked partner discrepancy was 7.9874e-15 of peak. All partner and sampling checks passed.

## Exact sphere comparison

Use the dielectric sphere series for both co-polarized channels. The cross terms vanish in the series. Give their largest computed amplitude in meters.

| Mode | Worst dB | Complex error / peak | Cross term m |
|:---|---:|---:|---:|
| direct | 0.3215308 | 0.0728746 | 5.35578e-05 |
| sample | 0.3215312 | 0.0728746 | 5.35577e-05 |
| fold | 0.3215308 | 0.0728746 | 5.35578e-05 |
| both | 0.3215312 | 0.0728746 | 5.35577e-05 |

## Repeat from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  for mode in direct sample; do
    for name in cube turned graded skew sphere poles; do
      nice -n 19 python -m checks.volume_orbits "$mode" "$name" || exit
    done
  done
) >results/orbit_control.jsonl
(
  for mode in fold both; do
    for name in cube turned graded skew sphere poles; do
      nice -n 19 python -m checks.volume_orbits "$mode" "$name" || exit
    done
  done
) >results/orbit_fast.jsonl
python -m checks.volume_orbit_report
~~~
