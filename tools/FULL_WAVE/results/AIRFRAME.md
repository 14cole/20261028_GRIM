# How much does the supplied aircraft shape matter?

Use additional tessellations from [UT Austin](PRIME.md) at the same revision and in the published orientation. [University license](../checks/AUSTIN_LICENSE.txt). This is a follow-up to the [aircraft warning audit](PRIME_AUDIT.md). No fitted material properties, angles or levels.

## Shape differences before remeshing

For each input and the finer CC surface, measure distances in both directions at every vertex, edge midpoint and triangle centroid. Pool these samples for the RMS and 99th percentile. The maximum is sampled, without a bound between points. No attempt is made to infer the original CAD curvature. IVA and IVB share the same shape. Linux x64, AMD EPYC 9V74 80-Core Processor, four CPU workers. One process per row, peak RSS in MiB.

| Shape | Input | Faces | CC faces | RMS μm | p99 μm | Input to CC max μm | CC to input max μm | s | MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| IVA | AA | 10,404 | 155,432 | 57.93 | 234.59 | 456.80 | 481.48 | 3.10 | 142.8 |
| IVA | AB | 20,360 | 155,432 | 38.06 | 177.19 | 376.50 | 372.21 | 3.03 | 143.8 |
| IVA | BB | 43,528 | 155,432 | 24.90 | 127.60 | 377.90 | 369.79 | 3.47 | 150.9 |
| IVA | BC | 80,214 | 155,432 | 14.40 | 73.55 | 379.21 | 262.76 | 4.11 | 157.4 |
| IVC | AA | 12,236 | 191,074 | 62.88 | 239.72 | 557.34 | 594.85 | 3.73 | 154.7 |
| IVC | AB | 23,626 | 191,074 | 38.14 | 167.87 | 380.27 | 394.56 | 3.79 | 152.0 |
| IVC | BB | 48,284 | 191,074 | 20.34 | 101.68 | 242.94 | 268.51 | 3.37 | 163.3 |
| IVC | BC | 92,764 | 191,074 | 10.90 | 55.98 | 237.47 | 238.58 | 5.43 | 174.0 |

## Holding the current space connectivity fixed

Start with the AA input and its standard solver mesh. In **refit** change only the destination of the final normal-offset fit to CC. Keep the triangle connectivity, hard movement caps, local sizes, seams, symmetry and projection count. The test checks the connectivity digest and the current count. Moving vertices also changes basis functions, areas and normals. A better average fit need not improve a local feature. In **CC** start from the finer source and run the full automatic mesher. Use direct looks throughout. Compare the AA rerun with the coarse grid from the two-grid audit. The other rows compare with the AA rerun on the same angles, all four complex channels, normalized by peak magnitude.

| Run | Source | Currents | Moved vertices | Max shift μm | RMS to CC μm | Max to CC μm | Max ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|
| IVA-7 | AA | 8,253 | 0 | 0.00 | 103.94 | 1439.19 | 1.794e-18 |
| IVA-7 | refit | 8,253 | 2,747 | 351.53 | 94.52 | 1437.92 | 0.02429 |
| IVA-7 | CC | 10,377 | 0 | 0.00 | 147.71 | 1294.83 | 0.03252 |
| IVC-7 | AA | 14,079 | 0 | 0.00 | 91.92 | 1050.35 | 9.324e-19 |
| IVC-7 | refit | 14,079 | 4,669 | 386.51 | 76.97 | 1049.00 | 0.0299 |
| IVC-7 | CC | 16,158 | 0 | 0.00 | 148.39 | 1170.38 | 0.04375 |
| IVB-7 | AA | 21,294 | 0 | 0.00 | 66.60 | 482.38 | 6.415e-20 |
| IVB-7 | refit | 21,294 | 3,547 | 249.73 | 51.01 | 571.92 | 0.01526 |
| IVB-7 | CC | 25,614 | 0 | 0.00 | 39.30 | 647.79 | 0.02078 |
| IVC-10.24 | AA | 20,037 | 0 | 0.00 | 70.53 | 590.98 | 5.255e-19 |
| IVC-10.24 | refit | 20,037 | 6,663 | 272.33 | 47.78 | 569.41 | 0.05624 |
| IVC-10.24 | CC | 22,332 | 0 | 0.00 | 46.23 | 964.11 | 0.07118 |

## Magnitude versus the published calculation

VV and HH, each sampled at 361 azimuths. Set the floor 40 dB below the published peak. The timing includes reading and preparing both tessellations, fitting, surface distance checks and solving. No elapsed time in this experiment is a production timing. The [raw rows](air_source.jsonl) include all four complex fields and separate measurement scores. [Every error over 3 dB](air_exceptions.csv).

| Run | Source | s | MiB | Through | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| IVA-7 | AA | 38.20 | 1110.6 | 719 | 84.28% | 8 | 5.6706 | 3 | 3 | 12.6202 |
| IVA-7 | refit | 36.62 | 1110.3 | 719 | 87.20% | 9 | 12.3881 | 3 | 3 | 15.6379 |
| IVA-7 | CC | 77.98 | 1616.1 | 719 | 78.58% | 15 | 16.1205 | 3 | 3 | 20.6965 |
| IVC-7 | AA | 87.16 | 2573.0 | 720 | 86.53% | 7 | 8.4710 | 2 | 2 | 12.2758 |
| IVC-7 | refit | 88.53 | 2572.3 | 720 | 91.81% | 5 | 4.2892 | 2 | 1 | 5.0751 |
| IVC-7 | CC | 150.14 | 3320.8 | 720 | 88.61% | 10 | 6.5756 | 2 | 0 | 2.9039 |
| IVB-7 | AA | 200.84 | 5039.4 | 719 | 86.65% | 7 | 4.0836 | 3 | 1 | 32.1865 |
| IVB-7 | refit | 254.04 | 5039.6 | 719 | 97.50% | 0 | 1.7731 | 3 | 1 | 24.8105 |
| IVB-7 | CC | 399.08 | 7170.0 | 719 | 99.03% | 0 | 2.1009 | 3 | 1 | 15.3344 |
| IVC-10.24 | AA | 242.13 | 4738.8 | 718 | 75.91% | 18 | 6.7775 | 4 | 3 | 16.0657 |
| IVC-10.24 | refit | 219.77 | 4723.4 | 718 | 93.45% | 5 | 5.9321 | 4 | 4 | 17.6519 |
| IVC-10.24 | CC | 319.55 | 5821.6 | 718 | 94.29% | 0 | 2.6024 | 4 | 2 | 16.4620 |

## Reproduce

Use the four-worker environment described in the README. The report also uses the archived AA fields. Use `--check` to rescore from the downloaded reference tables.

~~~bash
python -m checks.austin_download --aircraft
for name in IVA IVC; do
  for mesh in AA AB BB BC; do python -m checks.airframe "$name" "$mesh" --geometry || exit; done
done >results/air_geometry.jsonl
(
  python -m checks.airframe IVA AA --band 2 || exit
  python -m checks.airframe IVA refit --band 2 || exit
  python -m checks.airframe IVA CC --band 2 || exit
  python -m checks.airframe IVC AA --band 2 || exit
  python -m checks.airframe IVC refit --band 2 || exit
  python -m checks.airframe IVC CC --band 2 || exit
  python -m checks.airframe IVB AA --band 2 || exit
  python -m checks.airframe IVB refit --band 2 || exit
  python -m checks.airframe IVB CC --band 2 || exit
  python -m checks.airframe IVC AA --band 3 || exit
  python -m checks.airframe IVC refit --band 3 || exit
  python -m checks.airframe IVC CC --band 3 || exit
) >results/air_source.jsonl
python -m checks.airframe_report --check
~~~
