# The material at a sharp edge

Linux x64 on AMD EPYC 9V74 80-Core Processor, a four-core quota. Each run uses four native and BLAS threads except each single-thread GHOST pair. MiB is process peak resident memory. The host also ran short low-priority checks. Both targets carry a 2 mm layer of εr = 2.72 − 0.08j, μr = 1.15 − 0.02j over a PEC core. A flat cap and an ideal miter represent different physical bodies. Neither is a universal coating prescription.

## Bicone with a known meridian

The circular core has radius 96 mm with slope 0.1. Move both faces normally by 2 mm. Their ideal intersection lies 20.1 mm beyond the rim. The flat model cuts it at 98 mm, leaving a rectangular section 3.62 mm high in the meridian. See [the exact profiles](../checks/bevel_wave.py). Use 1.7 GHz and polar angles 0° to 180° every degree at azimuth 0°. G16 and G32 are independent round-body controls at two meridian resolutions. G32 time and memory include G16. The 3-D time covers meshing, solution and diagnostics. Automatic generates the coating from the core. Flat allows a bevel above three thicknesses. Point explicitly relaxes the miter limit to twelve. Drawn uses the specified outer profile as a second mesh with angular mirror planes. The final number in a 3-D label gives the input polygon sides.

| Run | Currents | Wall s | MiB | Relative residual | Cross m |
|:---|---:|---:|---:|---:|---:|
| flat-G32 and G16 | – | 44.021 | 250.0 | – | – |
| flat-automatic-standard-72 | 6,264 | 3.918 | 169.2 | 4.77e-15 | 2.6e-18 |
| flat-drawn-standard-72 | 29,160 | 7.253 | 502.0 | 1.93e-14 | 4.72e-16 |
| flat-automatic-fine-72 | 13,392 | 13.786 | 397.0 | 6.38e-15 | 1.5e-18 |
| point-G32 and G16 | – | 53.518 | 264.1 | – | – |
| point-automatic-standard-72 | 15,336 | 4.358 | 262.7 | 2.55e-14 | 2.35e-05 |
| point-drawn-standard-72 | 30,024 | 8.195 | 546.3 | 4.19e-14 | 3.92e-16 |
| point-automatic-fine-72 | 41,040 | 33.293 | 831.9 | 3.13e-14 | 6.51e-05 |
| flat-automatic-fine-144 | 13,680 | 13.237 | 411.2 | 6.36e-15 | 1.64e-18 |

## Every co-polar sample

The second field sets the joint co-polar peak and the −40 dB floor. The weak column reports the largest difference below this floor. The last column measures maximum complex change relative to peak. See the [complete fields](bevel_fields.csv) and [every difference over 1 dB](bevel_misses.csv). Cross is the largest of the two nominally zero channels. The final comparison changes the physical termination while holding the meridian resolution fixed.

| Test | Reference | Through | Within 1 dB | >3 | Worst dB | Angle and channel | Weak >3 | Weak dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| flat-G16 | flat-G32 | 337 | 100.00% | 0 | 0.040274 | 120° HH | 0 | 0.005389 | 0.0002252 |
| flat-automatic-standard-72 | flat-G32 | 337 | 100.00% | 0 | 0.79207 | 60° HH | 0 | 0.22837 | 0.009087 |
| flat-drawn-standard-72 | flat-G32 | 337 | 100.00% | 0 | 0.60526 | 59° HH | 0 | 0.13355 | 0.005762 |
| flat-automatic-fine-72 | flat-G32 | 337 | 100.00% | 0 | 0.55981 | 60° HH | 0 | 0.18807 | 0.006373 |
| point-G16 | point-G32 | 333 | 100.00% | 0 | 0.18208 | 123° HH | 2 | 3.5037 | 0.0004196 |
| point-automatic-standard-72 | point-G32 | 333 | 97.60% | 0 | 2.3971 | 125° HH | 2 | 16.687 | 0.01102 |
| point-drawn-standard-72 | point-G32 | 333 | 100.00% | 0 | 0.74599 | 125° HH | 2 | 5.0013 | 0.006628 |
| point-automatic-fine-72 | point-G32 | 333 | 98.80% | 0 | 1.9904 | 125° HH | 2 | 15.526 | 0.006561 |
| flat-automatic-fine-144 | flat-G32 | 337 | 100.00% | 0 | 0.44078 | 60° HH | 0 | 0.22443 | 0.005395 |
| flat-G32 | point-G32 | 333 | 61.86% | 46 | 13.698 | 55° HH | 5 | 40.591 | 0.06567 |

The termination alone changes 46 samples by over 3 dB through the pointed model’s floor. The largest change there is 13.698 dB. The two GHOST grids test convergence of the independent control. Flat and pointed results must each be scored against their own profile. The weak pointed result changes by over 3 dB between GHOST resolutions. Treat its weak differences as unresolved. The automatic point case also leaks cross polarization, even on the finer mesh. The explicit drawing with mirror planes largely removes this.

## Bicone alerts

* flat-automatic-standard-72. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat-automatic-fine-72. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* point-automatic-standard-72. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-standard-72. Cross-polar leakage above −80 dB of peak at 42 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* point-automatic-fine-72. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-fine-72. Cross-polar leakage above −80 dB of peak at 80 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* flat-automatic-fine-144. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh

## Repeat

Use the full GRIM checkout. The final command rescores the retained fields.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.bevel_wave flat ghost --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 1 || exit
  python -m checks.bevel_wave flat automatic --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 4 || exit
  python -m checks.bevel_wave flat drawn --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 4 || exit
  python -m checks.bevel_wave flat automatic --ghz 1.7 --sides 72 --panels 32 --quality fine --threads 4 || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.bevel_wave point ghost --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 1 || exit
  python -m checks.bevel_wave point automatic --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 4 || exit
  python -m checks.bevel_wave point drawn --ghz 1.7 --sides 72 --panels 32 --quality standard --threads 4 || exit
  python -m checks.bevel_wave point automatic --ghz 1.7 --sides 72 --panels 32 --quality fine --threads 4 || exit
  python -m checks.bevel_wave flat automatic --ghz 1.7 --sides 144 --panels 32 --quality fine --threads 4 || exit
) >results/bevel_cones.jsonl
python -m checks.bevel_report --cones-only --collect
python -m checks.bevel_report --cones-only
~~~
