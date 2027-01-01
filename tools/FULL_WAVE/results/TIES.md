# Direction of a cut through an edge

When the closest point is on a mesh edge or vertex, several facets can be tied. Face order and roundoff can then affect the direction used by the laminate, breaking a symmetry of the physical surface. Compare four methods at the same resolution and residual tolerance.

* Plain uses the normal of the nearest triangle.
* Point uses the line from cell center to the closest boundary point if longer than one millionth of a cell. This gives the same direction up to sign when the projection is interior to a face.
* Align averages fill fractions and outer products of normals over verified symmetries of the labeled mesh. Require a vertex permutation and an oriented triangle permutation with unchanged labels. Reflections reverse winding. Check every active cell. Require absolute differences in fill below 5e−13. For the averaged outer product use the leading eigenvector only if the largest eigenvalue exceeds 0.995 to avoid smoothing across large angles.
* Both combines point with align, in that order.

All candidates undergo the original [full tensor check](VOLUME_ORBITS.md) before reusing a solved direction. No material tensors are averaged. Compare complete azimuth cuts against [sphere controls](TENSORS.md). The input is a translated icosahedron refined three times with vertices on a 0.1 m sphere. Sphere uses εᵣ = 2.5 − 0.1j and μᵣ = 1. Radial has a varying tensor permittivity and permeability about the center. Mapped applies a nonradial change of coordinates to a uniform material. Its property field breaks the symmetry of the boundary.

| ID | medium | side count | azimuths | k₀a | elevation, degrees |
|---:|---|---:|---:|---:|---:|
| 0 | sphere | 8 | 360 | 1.61 | 14 |
| 1 | sphere | 10 | 144 | 1.48 | 14 |
| 2 | sphere | 12 | 144 | 1.61 | 14 |
| 3 | radial | 8 | 144 | 1.02 | 27 |
| 4 | radial | 10 | 36 | 1.48 | 14 |
| 5 | mapped | 8 | 72 | 0.98 | 27 |
| 6 | sphere | 18 | 24 | 1.48 | 14 |

## Complete sweeps

Linux x64, AMD EPYC 9V74 80-Core Processor, shared four-core quota, one worker per low-priority process, NumPy 2.3.5 and SciPy 1.17.0. Use a fresh process for each row. Times include the solve and diagnostics. Extra CPU gives the time in the pilot hook, including the repeated closest point search where applicable. MiB gives peak RSS. Counts for point and align use an angular sine threshold of 1e−8. Order counts accepted transforms of the constitutive tensors. Solved includes checks and fallbacks. Give VV and HH errors, maximum complex error divided by peak across all channels, maximum absolute leakage at the true cross-polarized zeros, largest VV or HH change from plain and number of alerts. All co-polarized samples exceed the −40 dB floor. [See errors over 1 dB](tie_misses.csv).

| ID | mode | point | align | order | solved | wall s | CPU s | extra ms | MiB | % in 1 dB | worst dB | >3 | ΔF | cross m | vs plain dB | alerts |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | plain | – | – | 2 | 71 | 13.934 | 3.942 | 0.00 | 74.0 | 96.25 | 1.0026 | 0 | 0.26234 | 7.1227e-05 | 0 | 2 |
| 0 | align | – | 24 | 24 | 24 | 5.206 | 1.920 | 47.71 | 73.7 | 98.61 | 1.00029 | 0 | 0.26206 | 6.8122e-05 | 0.0030966 | 2 |
| 0 | point | 24 | – | 24 | 24 | 3.100 | 1.917 | 3.58 | 73.9 | 100.00 | 0.994921 | 0 | 0.26137 | 6.5659e-05 | 0.0078576 | 2 |
| 0 | both | 24 | 0 | 24 | 24 | 2.626 | 2.015 | 24.72 | 74.0 | 100.00 | 0.994921 | 0 | 0.26137 | 6.5659e-05 | 0.0078576 | 2 |
| 0 | release | 24 | – | 24 | 24 | 1.600 | 1.272 | 0.00 | 74.0 | 100.00 | 0.994921 | 0 | 0.26137 | 6.5659e-05 | 0.0078576 | 2 |
| 1 | plain | – | – | 3 | 37 | 11.855 | 4.279 | 0.00 | 74.0 | 100.00 | 0.351788 | 0 | 0.063617 | 3.8055e-05 | 0 | 1 |
| 1 | align | – | 0 | 24 | 22 | 8.418 | 3.062 | 113.44 | 74.0 | 100.00 | 0.351788 | 0 | 0.063617 | 3.8055e-05 | 4.0502e-14 | 1 |
| 1 | point | 0 | – | 3 | 37 | 10.611 | 3.792 | 16.10 | 73.8 | 100.00 | 0.351788 | 0 | 0.063617 | 3.8055e-05 | 2.893e-14 | 1 |
| 1 | both | 0 | 0 | 24 | 22 | 14.122 | 2.509 | 49.40 | 74.0 | 100.00 | 0.351788 | 0 | 0.063617 | 3.8055e-05 | 3.0858e-14 | 1 |
| 1 | release | 0 | – | 24 | 22 | 3.441 | 2.718 | 0.00 | 73.8 | 100.00 | 0.351788 | 0 | 0.063617 | 3.8055e-05 | 3.0858e-14 | 1 |
| 2 | plain | – | – | 1 | 77 | 55.310 | 13.764 | 0.00 | 74.6 | 100.00 | 0.787353 | 0 | 0.18729 | 3.0865e-05 | 0 | 1 |
| 2 | align | – | 24 | 24 | 28 | 13.359 | 6.145 | 99.83 | 75.1 | 100.00 | 0.787226 | 0 | 0.18726 | 3.0842e-05 | 0.00025452 | 1 |
| 2 | point | 24 | – | 1 | 77 | 15.889 | 11.751 | 2.00 | 75.1 | 100.00 | 0.787224 | 0 | 0.18725 | 3.0815e-05 | 0.00030433 | 1 |
| 2 | both | 24 | 0 | 24 | 28 | 8.808 | 6.435 | 37.27 | 74.9 | 100.00 | 0.787224 | 0 | 0.18725 | 3.0815e-05 | 0.00030433 | 1 |
| 2 | release | 24 | – | 24 | 28 | 14.499 | 5.623 | 0.00 | 75.0 | 100.00 | 0.787224 | 0 | 0.18725 | 3.0815e-05 | 0.00030433 | 1 |
| 3 | plain | – | – | 2 | 67 | 9.924 | 7.522 | 0.00 | 74.0 | 100.00 | 0.0641653 | 0 | 0.0076478 | 1.5418e-05 | 0 | 1 |
| 3 | align | – | 24 | 24 | 30 | 6.805 | 3.119 | 24.41 | 74.1 | 100.00 | 0.0640313 | 0 | 0.0076356 | 1.4774e-05 | 0.00080644 | 1 |
| 3 | point | 24 | – | 24 | 30 | 11.413 | 3.202 | 2.60 | 73.9 | 100.00 | 0.0622348 | 0 | 0.0074448 | 1.4214e-05 | 0.0019305 | 1 |
| 3 | both | 24 | 0 | 24 | 30 | 9.136 | 3.268 | 129.44 | 73.9 | 100.00 | 0.0622348 | 0 | 0.0074448 | 1.4214e-05 | 0.0019305 | 1 |
| 3 | release | 24 | – | 24 | 30 | 17.919 | 4.405 | 0.00 | 73.6 | 100.00 | 0.0622348 | 0 | 0.0074448 | 1.4214e-05 | 0.0019305 | 1 |
| 4 | plain | – | – | 3 | 20 | 8.569 | 3.094 | 0.00 | 75.5 | 0.00 | 2.26824 | 0 | 0.23649 | 2.0958e-05 | 0 | 2 |
| 4 | align | – | 0 | 24 | 12 | 11.960 | 3.400 | 43.15 | 75.3 | 0.00 | 2.26824 | 0 | 0.23649 | 2.0958e-05 | 5.786e-14 | 2 |
| 4 | point | 0 | – | 3 | 20 | 10.266 | 3.717 | 3.17 | 75.2 | 0.00 | 2.26824 | 0 | 0.23649 | 2.0958e-05 | 3.2787e-14 | 2 |
| 4 | both | 0 | 0 | 24 | 12 | 4.972 | 3.527 | 95.89 | 75.6 | 0.00 | 2.26824 | 0 | 0.23649 | 2.0958e-05 | 5.4967e-14 | 2 |
| 4 | release | 0 | – | 24 | 12 | 23.600 | 3.252 | 0.00 | 75.2 | 0.00 | 2.26824 | 0 | 0.23649 | 2.0958e-05 | 5.786e-14 | 2 |
| 5 | plain | – | – | 1 | 72 | 16.386 | 5.920 | 0.00 | 73.9 | 100.00 | 0.224287 | 0 | 0.026091 | 8.8594e-05 | 0 | 3 |
| 5 | align | – | 24 | 1 | 72 | 25.244 | 6.285 | 31.57 | 74.0 | 100.00 | 0.224127 | 0 | 0.026079 | 8.8772e-05 | 0.00065554 | 3 |
| 5 | point | 24 | – | 1 | 72 | 36.239 | 9.835 | 1.39 | 73.4 | 100.00 | 0.222995 | 0 | 0.025933 | 8.79e-05 | 0.0014712 | 3 |
| 5 | both | 24 | 0 | 1 | 72 | 21.194 | 9.739 | 134.95 | 73.8 | 100.00 | 0.222995 | 0 | 0.025933 | 8.79e-05 | 0.0014712 | 3 |
| 5 | release | 24 | – | 1 | 72 | 20.113 | 6.498 | 0.00 | 73.8 | 100.00 | 0.222995 | 0 | 0.025933 | 8.79e-05 | 0.0014712 | 3 |
| 6 | plain | – | – | 1 | 24 | 37.078 | 14.705 | 0.00 | 83.2 | 100.00 | 0.312664 | 0 | 0.047249 | 1.6723e-05 | 0 | 1 |
| 6 | align | – | 96 | 24 | 9 | 12.565 | 5.871 | 88.40 | 83.2 | 100.00 | 0.312409 | 0 | 0.047213 | 1.6183e-05 | 0.00053444 | 1 |
| 6 | point | 96 | – | 1 | 24 | 28.261 | 16.406 | 6.14 | 82.7 | 100.00 | 0.312438 | 0 | 0.047218 | 1.6354e-05 | 0.00095823 | 1 |
| 6 | both | 96 | 0 | 24 | 9 | 24.697 | 7.036 | 41.72 | 83.6 | 100.00 | 0.312438 | 0 | 0.047218 | 1.6354e-05 | 0.00095823 | 1 |
| 6 | release | 96 | – | 24 | 9 | 38.414 | 6.920 | 0.00 | 83.2 | 100.00 | 0.312438 | 0 | 0.047218 | 1.6354e-05 | 0.00095823 | 1 |

Release at `7e4b64b` uses only small turns toward the closest point (absolute cosine above 0.995) and requires component agreement within 1e−8 up to sign after the direction change. The pilot hook time is zero on this path.

## Choice

Point alone cannot recover symmetries lost through roundoff in very small fill fractions. Both recovers the full discrete symmetry in the uniform and radial examples. The mapped case retains only the identity. The improvement in directions does not ensure a speedup on short cuts. The second radial example still misses the 1 dB target at every co-polarized sample. Keep the independent grid check. In the pilot combining point and align there was no need to turn any normal by more than roundoff after the point step. Limit the second step to small numerical differences.

## Repeat from the tool directory

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/tie_control
git archive 428a05e -- fullwave | tar -xf - -C scratch/tie_control
export PYTHONPATH="$PWD/scratch/tie_control:$PWD"
for i in {0..6}; do
  for m in plain align point both; do
    nice -n 19 python -P -m checks.tie_sweeps "$i" "$m" || exit
  done
done >results/tie_sweeps.jsonl
unset PYTHONPATH
mkdir -p scratch/tie_release
git archive 7e4b64b -- fullwave | tar -xf - -C scratch/tie_release
export PYTHONPATH="$PWD/scratch/tie_release:$PWD"
for i in {0..6}; do
  nice -n 19 python -P -m checks.tie_sweeps "$i" release || exit
done >results/tie_sweeps_release.jsonl
unset PYTHONPATH
python -m checks.tie_report --release
```
