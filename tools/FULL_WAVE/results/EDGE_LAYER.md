# Material corners below the long miter limit

The pilot uses a 72-sided metal bicone of radius 96 mm and height twice the radius times the slope. Each planar face is offset by the specified thickness, with a sharp miter. The layer has relative ε = 2.72 − 0.08i and μ = 1.15 − 0.02i. Compare with GHOST on the corresponding smooth meridian, using angular samples from 0° through 180° at one-degree steps. Score the 362 VV and HH amplitudes together. Cross is the maximum absolute cross-polarized amplitude in meters.

The intermediate slope exposed a failure with [air on a fixed grid](GRADIENT_BODY.md). Fix a warning below 60° based on the bisector geometry before testing three other slopes. A warning calls for review even if the error on this sample set is small.

| Shape | Slope | GHz | Layer mm | Miter ratio | Smooth angle ° |
|:---|---:|---:|---:|---:|---:|
| medium | 0.4 | 1.7 | 2 | 2.69258 | 43.6028 |

## Fields and cost

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, one worker per solve at low priority on a busy host. Wall time includes preparation and the field calculation, CPU seconds cover the same steps without queueing. MiB is peak RSS. The 32 and 64 rows refer to meridian panels per wavelength. Compare each result to 64. Its own error is unknown. Auto uses the public transmission solver, triangle forces the general dense mesh, circular and mirror opt in to ring smoothing or its mirror variant. Prism uses the given number of intervals through the coating. ΔF is peak absolute complex error divided by the peak control.

| Sweep | DoF | Wall s | CPU s | MiB | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | ΔF | Cross m | Wedge ° |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| medium-32-standard | – | 92.37 | 50.52 | 236.5 | 362 | 100.00% | 0 | 0.0048587 | 0 | 0 | 0 | 4.704e-05 | – | – |
| medium-64-standard | – | 128.02 | 85.44 | 648.2 | control | – | – | – | – | – | – | – | – | – |
| medium-auto-survey | 9720 | 17.96 | 9.22 | 185.1 | 362 | 96.13% | 0 | 1.359 | 0 | 0 | 0 | 0.01466 | 5.496e-05 | 43.6405 |
| medium-auto-standard | 14904 | 13.66 | 11.81 | 252.2 | 362 | 100.00% | 0 | 0.4542 | 0 | 0 | 0 | 0.008088 | 9.441e-06 | 43.6405 |
| medium-prism1-survey | 1514 | 2.98 | 1.32 | 84.3 | 362 | 95.03% | 0 | 2.0676 | 0 | 0 | 0 | 0.03652 | 4.252e-18 | 43.7688 |
| medium-prism1-standard | 4314 | 6.06 | 2.29 | 117.8 | 362 | 92.82% | 0 | 2.6626 | 0 | 0 | 0 | 0.03387 | 2.133e-18 | 43.5861 |
| medium-triangle-survey | 1944 | 8.17 | 3.21 | 84.5 | 362 | 96.13% | 0 | 1.3213 | 0 | 0 | 0 | 0.01667 | 4.062e-18 | 43.7688 |
| medium-triangle-standard | 5544 | 28.09 | 16.45 | 151.6 | 362 | 100.00% | 0 | 0.29832 | 0 | 0 | 0 | 0.01137 | 2.91e-18 | 43.5861 |
| medium-auto-fine | 41904 | 212.71 | 115.80 | 838.9 | 362 | 100.00% | 0 | 0.19375 | 0 | 0 | 0 | 0.003742 | 2.369e-05 | 43.6405 |
| medium-prism1-fine | 9074 | 7.88 | 7.77 | 257.0 | 362 | 91.16% | 0 | 2.8136 | 0 | 0 | 0 | 0.02741 | 1.533e-18 | 42.8949 |
| medium-prism2-standard | 6780 | 3.06 | 2.99 | 180.7 | 362 | 93.37% | 0 | 2.5616 | 0 | 0 | 0 | 0.03139 | 2.205e-18 | 43.5861 |
| medium-mirror-standard | 29160 | 20.89 | 20.81 | 502.7 | 362 | 100.00% | 0 | 0.41116 | 0 | 0 | 0 | 0.005076 | 1.866e-16 | 43.6405 |
| medium-circular-standard | 44712 | 33.59 | 29.30 | 487.4 | 362 | 100.00% | 0 | 0.1868 | 0 | 0 | 0 | 0.006423 | 2.672e-06 | 43.6070 |

[All errors over 1 dB](edge_layer_misses.csv). The split is 40 dB below the reference peak. For medium the angle comes from replaying preflight. Its archived Maxwell runs predate the new warning.

## Replay old preflights

Replan the previously run pilot and the [plain explicit interfaces](WEDGE.md) with the updated check. No currents are solved here. Check that dimension and options other than thread count agree. The first count includes all the alerts in the previous run. The second counts current preflight alerts only.

| Prior field | DoF | Prior alerts | Plan alerts | Wedge ° | Wall s | MiB |
|:---|---:|---:|---:|---:|---:|---:|
| medium-auto-survey | 9720 | 1 | 1 | 43.6405 | 0.90 | 88.7 |
| medium-auto-standard | 14904 | 0 | 1 | 43.6405 | 1.94 | 94.7 |
| medium-prism1-survey | 1514 | 0 | 1 | 43.7688 | 1.06 | 94.7 |
| medium-prism1-standard | 4314 | 0 | 1 | 43.5861 | 3.93 | 94.7 |
| medium-triangle-survey | 1944 | 0 | 1 | 43.7688 | 1.60 | 94.7 |
| medium-triangle-standard | 5544 | 0 | 1 | 43.5861 | 2.30 | 94.7 |
| medium-auto-fine | 41904 | 1 | 1 | 43.6405 | 15.05 | 111.5 |
| medium-prism1-fine | 9074 | 0 | 1 | 42.8949 | 2.08 | 111.5 |
| medium-prism2-standard | 6780 | 0 | 1 | 43.5861 | 1.83 | 111.5 |
| medium-mirror-standard | 29160 | 0 | 1 | 43.6405 | 12.65 | 111.5 |
| medium-circular-standard | 44712 | 0 | 1 | 43.6070 | 13.47 | 149.4 |
| point-plain-72-standard-gNone-qNone | 30024 | 0 | 1 | 11.4320 | 14.33 | 149.4 |
| point-plain-144-standard-gNone-qNone | 60048 | 0 | 1 | 11.4239 | 12.33 | 152.4 |
| point-plain-144-standard-g0.24-qNone | 75600 | 0 | 1 | 11.4239 | 26.84 | 156.4 |
| point-plain-144-fine-gNone-qNone | 80784 | 1 | 1 | 11.4239 | 68.39 | 159.0 |
| flat-plain-144-standard-gNone-qNone | 58320 | 0 | 1 | 11.4239 | 33.24 | 159.0 |
| point-plain-72-standard-gNone-q0.001 | 30024 | 0 | 1 | 11.4320 | 33.13 | 159.0 |

## Alerts in the field runs

* medium-auto-survey. Cross-polar leakage above −80 dB of peak at 78 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* medium-auto-fine. Cross-polar leakage above −80 dB of peak at 48 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry

## Reproduce

The old pilot uses solver commit `0f670f9`, before the warning in `fe54735`. Use the archived pilot to check which diagnostics were originally quiet. Regenerating with current code includes the warning. Raw measurements are in [edge_layer](edge_layer.jsonl), [acute_replay](acute_replay.jsonl).

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.edge_layer medium 32 standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium 64 standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium auto survey --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium auto standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium prism1 survey --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium prism1 standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium triangle survey --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium triangle standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium auto fine --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium prism1 fine --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium prism2 standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium mirror standard --sides 72 || exit
  nice -n 19 python -m checks.edge_layer medium circular standard --sides 72 || exit
) >results/edge_layer.jsonl
nice -n 19 python -m checks.acute_replay >results/acute_replay.jsonl
python -m checks.edge_layer_report
~~~
