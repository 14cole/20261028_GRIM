# How much geometry could be missing between input vertices?

Keep the drawn mesh fixed. A second solver mesh can better follow the same triangles while missing the same curvature. This offline check estimates the possible scale of that effect from the input alone. A straight chord can also be the exact intended shape. The diagnostic cannot distinguish these possibilities.

On either side of a 30° or sharper turn, form angle-weighted vertex normals on each connected smooth fan separately. Project each chord onto the two tangent planes, giving endpoint derivatives u and v in unit chord time. A cubic Hermite curve moves its midpoint by (u − v)/8. Keep the transverse part. The tangent trial leaves corners and rims straight. The crease trial projects the derivatives along the intersection of both planes at a crease and uses the face tangent at a free edge. Neither changes any field produced by the user solver.

Check every edge midpoint against the smooth control or the finer input. Weight squared distances by a third of each incident face area. The error before and after moving each point is its distance to the closest point on the control. A displaced rim can remain on a flat end, giving zero distance both times. Local RMS is the RMS difference between predicted displacement length and original distance, including estimates in either direction. Under and worse count midpoints at which the prediction was too small and the new point was farther from the control, respectively. Use a 10⁻¹¹ m numerical allowance.

Linux on AMD EPYC 9V74 80-Core Processor, four-core quota. One low-priority worker per case with other jobs running. Wall and CPU seconds cover indexing and the predictor. Peak process RSS also includes evaluating the control. These are tests of geometry alone.

## Analytic controls

The can is 0.5 m long and 0.1 m in radius. The number is the number of sides. The box has two 0.2 m sides and one 0.5 m side. The sphere and ellipsoid levels count uniform subdivisions from an icosahedron. The radius is 0.1 m and the ellipsoid scales the three axes by 1, 2 and 0.85. The sphere distances are radial. The ellipsoid uses a Lagrange multiplier checked by substitution.

Distances in micrometers.

| Shape | Rule | Edges | Wall s | CPU s | MiB | Pred RMS | Old RMS | New RMS | Local RMS | Pred max | Old max | New max | Under | Worse |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| box 1 | tangent | 18 | 0.0074 | 0.0074 | 62.8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| box 1 | crease | 18 | 0.0151 | 0.0070 | 63.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| can 16 | tangent | 96 | 0.0028 | 0.0028 | 62.4 | 985.28 | 1014.3 | 29.048 | 29.048 | 1866.4 | 1921.5 | 55.026 | 16 | 0 |
| can 16 | crease | 96 | 0.0058 | 0.0058 | 62.7 | 1460.1 | 1014.3 | 29.048 | 1078 | 1866.4 | 1921.5 | 55.026 | 16 | 0 |
| can 36 | tangent | 216 | 0.0059 | 0.0059 | 62.7 | 199.48 | 200.62 | 1.1437 | 1.1437 | 378.36 | 380.53 | 2.1693 | 36 | 0 |
| can 36 | crease | 216 | 0.0081 | 0.0081 | 62.7 | 295.82 | 200.62 | 1.1437 | 218.45 | 378.36 | 380.53 | 2.1693 | 36 | 0 |
| can 72 | tangent | 432 | 0.0084 | 0.0084 | 62.8 | 50.096 | 50.167 | 0.071599 | 0.071599 | 95.042 | 95.178 | 0.13584 | 72 | 0 |
| can 72 | crease | 432 | 0.0044 | 0.0044 | 62.6 | 74.3 | 50.167 | 0.071599 | 54.873 | 95.042 | 95.178 | 0.13584 | 72 | 0 |
| can 144 | tangent | 864 | 0.0099 | 0.0099 | 62.6 | 12.538 | 12.543 | 0.0044768 | 0.0044768 | 23.789 | 23.797 | 0.008494 | 144 | 0 |
| can 144 | crease | 864 | 0.0098 | 0.0060 | 62.6 | 18.597 | 12.543 | 0.0044768 | 13.734 | 23.789 | 23.797 | 0.008494 | 144 | 0 |
| sphere 2 | tangent | 480 | 0.0577 | 0.0091 | 62.8 | 1122.4 | 1148.1 | 41.352 | 41.344 | 1264.3 | 1328.5 | 95.547 | 360 | 0 |
| sphere 2 | crease | 480 | 0.0053 | 0.0053 | 62.7 | 1122.4 | 1148.1 | 41.352 | 41.344 | 1264.3 | 1328.5 | 95.547 | 360 | 0 |
| sphere 3 | tangent | 1,920 | 0.0336 | 0.0336 | 62.6 | 287.5 | 289.94 | 6.5552 | 6.555 | 331.92 | 339.43 | 20.343 | 1,380 | 0 |
| sphere 3 | crease | 1,920 | 0.0404 | 0.0234 | 62.7 | 287.5 | 289.94 | 6.5552 | 6.555 | 331.92 | 339.43 | 20.343 | 1,380 | 0 |
| sphere 4 | tangent | 7,680 | 0.0467 | 0.0271 | 65.6 | 72.416 | 72.669 | 1.139 | 1.1389 | 84.825 | 85.329 | 4.8471 | 4,800 | 0 |
| sphere 4 | crease | 7,680 | 0.0722 | 0.0544 | 65.6 | 72.416 | 72.669 | 1.139 | 1.1389 | 84.825 | 85.329 | 4.8471 | 4,800 | 0 |
| ellipsoid 2 | tangent | 480 | 0.0046 | 0.0044 | 62.6 | 1252.4 | 1270.9 | 68.282 | 68.095 | 2026.2 | 2341.9 | 320.73 | 228 | 0 |
| ellipsoid 2 | crease | 480 | 0.0040 | 0.0040 | 62.6 | 1252.4 | 1270.9 | 68.282 | 68.095 | 2026.2 | 2341.9 | 320.73 | 228 | 0 |
| ellipsoid 3 | tangent | 1,920 | 0.0153 | 0.0152 | 62.7 | 319.21 | 321.29 | 8.2011 | 8.1988 | 593.38 | 651.34 | 57.979 | 1,020 | 0 |
| ellipsoid 3 | crease | 1,920 | 0.0558 | 0.0203 | 62.6 | 319.21 | 321.29 | 8.2011 | 8.1988 | 593.38 | 651.34 | 57.979 | 1,020 | 0 |
| ellipsoid 4 | tangent | 7,680 | 0.0408 | 0.0382 | 65.8 | 80.304 | 80.546 | 1.3189 | 1.3189 | 157.71 | 168.51 | 10.797 | 4,252 | 0 |
| ellipsoid 4 | crease | 7,680 | 0.0455 | 0.0454 | 65.8 | 80.304 | 80.546 | 1.3189 | 1.3189 | 157.71 | 168.51 | 10.797 | 4,252 | 0 |

## Reproduce

Raw distances and timings are in [chord_analytic](chord_analytic.jsonl). For aircraft get the input files with the commands in [the first study](PRIME.md).

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_chord
(
  for args in 'box 1' 'can 16' 'can 36' 'can 72' 'can 144' 'sphere 2' 'sphere 3' 'sphere 4' 'ellipsoid 2' 'ellipsoid 3' 'ellipsoid 4'; do
    for mode in tangent crease; do
      nice -n 19 python -m checks.chord $args "$mode" || exit
    done
  done
) >results/chord_analytic.jsonl
python -m checks.chord_report
~~~
