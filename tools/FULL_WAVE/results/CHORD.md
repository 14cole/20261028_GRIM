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

## Aircraft held for evaluation

The [UT Austin PRIME inputs](PRIME.md) differ in both vertex positions and connectivity. The CC file at small scale is the reference here. Its own row compares CC to itself. Preselect the rules on analytic surfaces. Hold the rules fixed for every supplied aircraft surface.

Distances in micrometers.

| Shape | Rule | Edges | Wall s | CPU s | MiB | Pred RMS | Old RMS | New RMS | Local RMS | Pred max | Old max | New max | Under | Worse |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| IVA AA | tangent | 15,606 | 0.2545 | 0.2111 | 93.3 | 35.137 | 59.24 | 43.387 | 42.21 | 215.63 | 436.19 | 366.4 | 7,286 | 3,510 |
| IVA AA | crease | 15,606 | 0.4089 | 0.1004 | 93.5 | 36.9 | 59.24 | 43.149 | 42.51 | 390.96 | 436.19 | 366.42 | 6,752 | 3,860 |
| IVA AB | tangent | 30,540 | 1.5495 | 0.4453 | 96.6 | 21.342 | 38.441 | 30.449 | 29.862 | 156.22 | 371.08 | 371.08 | 11,868 | 7,760 |
| IVA AB | crease | 30,540 | 1.0971 | 0.3780 | 96.4 | 22.195 | 38.441 | 30.418 | 30.124 | 292.62 | 371.08 | 371.65 | 11,104 | 8,242 |
| IVA BB | tangent | 65,292 | 0.6010 | 0.4870 | 115.4 | 11.248 | 25.696 | 22.546 | 22.243 | 98.934 | 377.9 | 377.9 | 23,663 | 18,916 |
| IVA BB | crease | 65,292 | 0.8859 | 0.4350 | 116.0 | 11.774 | 25.696 | 22.536 | 22.355 | 191.16 | 377.9 | 378.27 | 22,529 | 19,582 |
| IVA BC | tangent | 120,321 | 4.1603 | 1.4190 | 139.1 | 7.0959 | 14.772 | 13.377 | 13.024 | 68.883 | 379.21 | 379.21 | 40,705 | 49,752 |
| IVA BC | crease | 120,321 | 4.3596 | 1.1082 | 139.2 | 7.3776 | 14.772 | 13.376 | 13.09 | 146.32 | 379.21 | 379.22 | 39,220 | 50,784 |
| IVA CC | tangent | 233,148 | 3.3043 | 2.4732 | 199.5 | 4.4619 | 1.1041e-12 | 4.4509 | 4.4619 | 60.063 | 2.7759e-11 | 59.621 | 0 | 227,882 |
| IVA CC | crease | 233,148 | 8.8235 | 2.3027 | 200.4 | 4.4935 | 1.1041e-12 | 4.4593 | 4.4935 | 60.063 | 2.7759e-11 | 59.621 | 0 | 230,810 |
| IVC AA | tangent | 18,354 | 0.2228 | 0.1801 | 101.6 | 43.435 | 66.508 | 47.128 | 45.585 | 232.78 | 557.34 | 557.63 | 8,497 | 4,304 |
| IVC AA | crease | 18,354 | 0.0993 | 0.0800 | 99.8 | 44.691 | 66.508 | 46.963 | 46.286 | 391.08 | 557.34 | 557.63 | 7,680 | 4,798 |
| IVC AB | tangent | 35,439 | 0.3923 | 0.3150 | 101.5 | 24.387 | 38.978 | 29.472 | 28.738 | 215 | 380.27 | 374.58 | 13,429 | 8,102 |
| IVC AB | crease | 35,439 | 0.5327 | 0.4305 | 103.6 | 25.238 | 38.978 | 29.378 | 29.1 | 295.24 | 380.27 | 374.58 | 12,244 | 8,685 |
| IVC BB | tangent | 72,426 | 1.8517 | 1.2305 | 121.9 | 13.091 | 23.709 | 18.689 | 18.355 | 97.19 | 242.94 | 232.9 | 23,527 | 16,720 |
| IVC BB | crease | 72,426 | 0.7262 | 0.5967 | 124.1 | 13.761 | 23.709 | 18.652 | 18.68 | 192.13 | 242.94 | 208.11 | 21,847 | 17,608 |
| IVC BC | tangent | 139,146 | 2.3719 | 1.5650 | 156.9 | 7.9191 | 10.757 | 8.5853 | 8.3184 | 68.886 | 237.47 | 240.66 | 46,748 | 50,364 |
| IVC BC | crease | 139,146 | 1.6772 | 1.5762 | 157.4 | 8.1571 | 10.757 | 8.5719 | 8.4584 | 146.33 | 237.47 | 240.66 | 44,358 | 51,670 |
| IVC CC | tangent | 286,611 | 3.5948 | 2.8698 | 229.5 | 4.7679 | 1.127e-12 | 4.755 | 4.7679 | 60.927 | 2.7756e-11 | 59.99 | 0 | 277,712 |
| IVC CC | crease | 286,611 | 5.9314 | 3.9147 | 234.5 | 4.9786 | 1.127e-12 | 4.767 | 4.9786 | 97.84 | 2.7756e-11 | 59.99 | 0 | 281,722 |

## Reproduce

Raw distances and timings are in [chord_analytic](chord_analytic.jsonl), [chord_air](chord_air.jsonl). For aircraft get the input files with the commands in [the first study](PRIME.md).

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
(
  for args in 'IVA AA' 'IVA AB' 'IVA BB' 'IVA BC' 'IVA CC' 'IVC AA' 'IVC AB' 'IVC BB' 'IVC BC' 'IVC CC'; do
    for mode in tangent crease; do
      nice -n 19 python -m checks.chord $args "$mode" || exit
    done
  done
) >results/chord_air.jsonl
python -m checks.chord_report --air
~~~
