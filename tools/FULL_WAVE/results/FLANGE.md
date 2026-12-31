# A sheet meeting an impedance cylinder

Linux x64, AMD EPYC 9V74 80-Core Processor, one CPU thread per process on a four-core quota. Wall seconds and peak RSS include other work in each process. Other jobs were sharing the processor. These are error experiments. Use the timing data only as an indication of cost. See [RINGS.md](RINGS.md) for the independent reference and checks on it.

## Rotational triangle solver versus an independent meridian calculation

An annular flange extends from radius 45 mm to 93 mm in the plane of symmetry of a cylinder 110 mm long. The sheet contacts the two cylinder bands along the same circle. At 1.2 GHz, measure 73 polar angles from 0° to 180° in both VV and HH. Short is all PEC. Sheet puts 85 + 15j ohms on the flange. Loaded applies 70 + 35j ohms on the cylinder only. Both uses both surface laws. The 3-D solve revolves the input into 64 sectors of flat triangles. The reference resolves the ring and azimuthal harmonics separately at the tight setting. The pilot uses minimum 420. The bridge experiment lets magnetic current cross a shorted junction. Normal is a repeated standard run without the bridge.

The dB and complex values below are against the tight reference. Several raw logs use an earlier comparison against a finite flange or the fine ring check. See flange_scores.jsonl for every look differing by more than 1 dB against tight. Weak means more than 40 dB below the joint reference peak. Cross is maximum cross-polar leakage in meters. Rotational and reflection symmetry require zero cross polarization in this cut. Complex is maximum copolar field error divided by the reference peak.

| Law | Mesh | Currents | Wall s | MiB | Within 1 dB | Worst dB | Weak | Weak worst dB | Complex | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded | pilot | 6464 | 6.78 | 135.5 | 95.89% | 2.2131 | 0 | 0 | 0.03869 | 5.4e-05 |
| both | pilot | 6528 | 4.78 | 137.2 | 100.00% | 0.73 | 0 | 0 | 0.02728 | 2.196e-05 |
| short | pilot | 3648 | 5.52 | 106.1 | 91.78% | 1.7577 | 0 | 0 | 0.04671 | 9.65e-05 |
| sheet | pilot | 3648 | 14.87 | 108.8 | 100.00% | 0.75313 | 0 | 0 | 0.02919 | 3.048e-05 |
| loaded | pilot bridge | 6528 | 11.86 | 139.2 | 95.89% | 2.214 | 0 | 0 | 0.03866 | 5.409e-05 |
| loaded | normal | 28288 | 39.35 | 492.9 | 98.63% | 1.0224 | 0 | 0 | 0.01906 | 1.141e-05 |
| loaded | standard bridge | 28416 | 29.09 | 497.7 | 98.63% | 1.0224 | 0 | 0 | 0.01906 | 1.142e-05 |
| short | standard | 15744 | 7.65 | 274.1 | 100.00% | 0.88234 | 0 | 0 | 0.02258 | 2.134e-05 |
| sheet | standard | 15744 | 27.88 | 274.4 | 100.00% | 0.38636 | 0 | 0 | 0.01326 | 5.725e-06 |
| loaded | standard | 28288 | 17.96 | 494.2 | 98.63% | 1.0224 | 0 | 0 | 0.01906 | 1.141e-05 |
| both | standard | 28416 | 63.26 | 494.2 | 100.00% | 0.31555 | 0 | 0 | 0.01245 | 4.094e-06 |
| short | fine | 22272 | 50.33 | 387.1 | 100.00% | 0.63857 | 0 | 0 | 0.01554 | 1.286e-05 |
| sheet | fine | 22272 | 52.35 | 386.4 | 100.00% | 0.30262 | 0 | 0 | 0.009438 | 3.409e-06 |
| loaded | fine | 40192 | 103.82 | 801.1 | 100.00% | 0.72484 | 0 | 0 | 0.01285 | 6.892e-06 |
| both | fine | 40320 | 116.84 | 805.5 | 100.00% | 0.22885 | 0 | 0 | 0.008906 | 2.379e-06 |

The two bridge choices are almost indistinguishable here. Retain zero line voltage at a perfect junction, and continuity between the two skin faces for a resistive branch. These examples cannot determine whether a different microscopic contact with a finite bonding resistance would give the same answer. There is no lumped contact resistance in the model.

## Limits of the GHOST comparison

GHOST refused the direct zero-thickness comparisons. Its round-body reader requires a single chain for PEC and sheets. It also refuses a sheet with an opaque skin. The exact reasons are in flange_reference.jsonl. Instead give GHOST a resolved, perfect metal flange and keep the cylinder impedance. The difference between 14 and 28 panels per requested segment checks its internal stability. The last two columns compare the 28-panel response to the zero-thickness tight Fourier result. This is a change in geometry. It should be interpreted as a limiting trend.

| Flange mm | Wall s | MiB | GHOST change dB | Worst dB | Complex |
|---:|---:|---:|---:|---:|---:|
| 1 | 24.38 | 215.9 | 0.09373 | 1.439 | 0.05275 |
| 0.5 | 91.58 | 200.8 | 0.07546 | 0.7879 | 0.02936 |
| 0.25 | 50.29 | 192.4 | 0.08086 | 0.4241 | 0.01641 |

## Independent double assembly of skew junctions

Randomly perturb a tetrahedron and a two-triangle fin, shuffle the faces and test all four complex polarizations at 13 oblique directions. For each seed use both sheet types, with and without a separate bare patch. The reference embeds a separately enumerated magnetic map in an electric test space and integrates the surface mass by quadrature. It uses static potential subtraction and a direct remainder. Both calculations use the same input triangles. This tests basis construction, integration, signs and field assembly, leaving discretization error unmeasured. The following costs sum the 12 runs per order. MiB includes both methods. Errors are maxima.

| Quadrature order | Reference s | Native s | MiB | Worst dB | Weak worst dB | Complex |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 3.629 | 0.805 | 62.2 | 0.0010841 | 0.0011097 | 7.13e-06 |
| 9 | 27.017 | 2.179 | 76.3 | 0.00024216 | 0.00044817 | 1.118e-06 |

## Reproduce from tools/FULL_WAVE

Generate the GHOST controls first. Its three direct refusals are expected.

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for row in short sheet loaded "loaded --width .001" "loaded --width .0005" "loaded --width .00025"; do
  nice -n 15 python -m checks.flange $row --prepare || exit
done >results/flange_reference.jsonl
```

Run the reproduction block in [RINGS.md](RINGS.md), then the triangle cases below. The GHOST commands require the checkout. All timing records use one worker.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
pilot='{"threads":1,"minimum":420}'
for test in loaded both short sheet; do
  nice -n 15 python -m checks.flange "$test" --tag pilot --options "$pilot" || exit
done >results/flange_pilot.jsonl
for test in "onward --bridge" "normal" "standard --bridge"; do
  opts='{"threads":1}'
  if test "${test%% *}" = onward; then opts=$pilot; fi
  nice -n 15 python -m checks.flange loaded --tag $test --options "$opts" --compare flange-loaded-1.2-0.001.npz || exit
done >results/flange_joins.jsonl
for quality in standard fine; do
  for test in short sheet loaded both; do
    nice -n 15 python -m checks.flange "$test" --tag "result-$quality" --options "{\"threads\":1,\"quality\":\"$quality\"}" --compare "ring-$test-fine.npz" || exit
  done
done >results/flange_accepted.jsonl
nice -n 15 python -m checks.mixed_reference >results/mixed_reference.jsonl
nice -n 15 python -m checks.mixed_reference --order 9 >results/mixed_reference9.jsonl
python -m checks.flange_report --score
python -m unittest checks.test_mixed_surface
```
