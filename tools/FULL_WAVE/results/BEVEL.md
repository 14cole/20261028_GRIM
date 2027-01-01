# The material at a sharp edge

Linux x64 on AMD EPYC 9V74 80-Core Processor, a four-core quota. Each run uses four native and BLAS threads except each single-thread GHOST pair. MiB is process peak resident memory. The host also ran short low-priority checks. Both targets carry a 2 mm layer of εr = 2.72 − 0.08j, μr = 1.15 − 0.02j over a PEC core. A flat cap and an ideal miter represent different physical bodies. Neither is a universal coating prescription.

## Bicone with a known meridian

The circular core has radius 96 mm with slope 0.1. Move both faces normally by 2 mm. Their ideal intersection lies 20.1 mm beyond the rim. The flat model cuts it at 98 mm, leaving a rectangular section 3.62 mm high in the meridian. See [the exact profiles](../checks/bevel_wave.py). Use 1.7 GHz and polar angles 0° to 180° every degree at azimuth 0°. G denotes an independent GHOST round-body control. Each time and memory measurement covers a pair of meridian resolutions. The 3-D time covers meshing, solution and diagnostics. Automatic generates the coating from the core. Flat allows a bevel above three thicknesses. Point explicitly relaxes the miter limit to twelve. Drawn uses the specified outer profile as a second mesh with angular mirror planes. The final number in a 3-D label gives the input polygon sides. Mirror adds angular mirror planes to the automatic case.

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
| flat-G64 and G32 | – | 65.791 | 687.8 | – | – |
| flat-drawn-fine-144 | 80,784 | 49.249 | 1228.9 | 4.86e-14 | 9.21e-16 |
| flat-automatic-fine-72-mirror | refused | 0.340 | 78.8 | – | – |
| point-G64 and G32 | – | 80.521 | 681.5 | – | – |
| point-drawn-fine-144 | 80,784 | 47.226 | 1251.2 | 8.64e-14 | 6.9e-16 |
| point-automatic-fine-72-mirror | 80,784 | 93.781 | 2565.2 | 9.33e-14 | 4.36e-16 |
| point-automatic-fine-144 | 41,040 | 21.387 | 518.6 | 4.78e-14 | 6.52e-05 |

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
| flat-G32 | flat-G64 | 337 | 100.00% | 0 | 0.03317 | 122° HH | 0 | 0.0040958 | 0.0001609 |
| flat-drawn-fine-144 | flat-G64 | 337 | 100.00% | 0 | 0.19621 | 60° HH | 0 | 0.090723 | 0.002921 |
| point-G32 | point-G64 | 333 | 100.00% | 0 | 0.074105 | 123° HH | 0 | 0.27108 | 0.0001539 |
| point-drawn-fine-144 | point-G64 | 333 | 98.80% | 0 | 1.6008 | 55° HH | 2 | 14.655 | 0.004791 |
| point-automatic-fine-72-mirror | point-G64 | 333 | 98.80% | 0 | 1.0445 | 55° HH | 2 | 10.585 | 0.00389 |
| point-automatic-fine-144 | point-G64 | 333 | 97.60% | 0 | 2.4988 | 55° HH | 2 | 18.265 | 0.007361 |
| flat-automatic-standard-72 | flat-G64 | 337 | 100.00% | 0 | 0.81029 | 60° HH | 0 | 0.22522 | 0.0092 |
| flat-drawn-standard-72 | flat-G64 | 337 | 100.00% | 0 | 0.63834 | 59° HH | 0 | 0.13584 | 0.005875 |
| flat-automatic-fine-72 | flat-G64 | 337 | 100.00% | 0 | 0.57803 | 60° HH | 0 | 0.18492 | 0.006487 |
| point-automatic-standard-72 | point-G64 | 333 | 97.60% | 0 | 2.3308 | 55° HH | 2 | 16.958 | 0.01115 |
| point-drawn-standard-72 | point-G64 | 333 | 100.00% | 0 | 0.67968 | 55° HH | 2 | 5.2723 | 0.006754 |
| point-automatic-fine-72 | point-G64 | 333 | 98.80% | 0 | 1.9241 | 55° HH | 2 | 15.797 | 0.006454 |
| flat-automatic-fine-144 | flat-G64 | 337 | 100.00% | 0 | 0.459 | 60° HH | 0 | 0.22127 | 0.005509 |
| flat-G64 | point-G64 | 333 | 61.86% | 46 | 13.746 | 125° HH | 5 | 40.84 | 0.06561 |

The termination alone changes 46 samples by over 3 dB through the pointed model’s floor. The largest change there is 13.746 dB. Successive GHOST grids test convergence of the independent control. Flat and pointed results must each be scored against their own profile. The weak pointed result changes by over 3 dB between G16 and G32. Between G32 and G64 the weak maximum drops to 0.27108 dB. The finer drawn point still has large errors there. The automatic point case also leaks cross polarization, even on the finer mesh. The explicit drawing with mirror planes largely removes this.

## Bicone alerts

* flat-automatic-standard-72. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat-automatic-fine-72. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* point-automatic-standard-72. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-standard-72. Cross-polar leakage above −80 dB of peak at 42 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* point-automatic-fine-72. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-fine-72. Cross-polar leakage above −80 dB of peak at 80 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* flat-automatic-fine-144. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat-automatic-fine-72-mirror. Cyclic modes need complete, aligned polygon rings with uniform labels on every strip
* point-drawn-fine-144. Exterior fields fail to cancel inside the body (maximum 0.178 times the incident field). Check mesh resolution, resonances and material interfaces
* point-automatic-fine-72-mirror. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-fine-144. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* point-automatic-fine-144. Cross-polar leakage above −80 dB of peak at 80 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry

## Finned rocket at 1.5 GHz

Use the 100 inch rocket and all 360 equatorial azimuths. This model has no independent field control. Compare with the [miter study](MESH_LAYER.md) using the same legacy mesh order. All 3-D runs are end to end. Differences include the changes to geometry and basis. Inspect the [flat cap fields](bevel_rocket.csv).

| Run | Currents | Wall s | MiB | Relative residual | Interior max | Cross m |
|:---|---:|---:|---:|---:|---:|---:|
| flat-survey | 58,356 | 118.449 | 1693.2 | 1.28e-05 | 0.004833 | 2.38e-16 |
| flat-standard | 88,896 | 247.879 | 2752.1 | 1.31e-05 | 0.001484 | 2.7e-16 |
| flat-fine | 201,540 | 1946.813 | 2945.3 | 2.39e-05 | 0.0005112 | 1.44e-16 |

| Test | Reference | Through | Within 1 dB | >3 | Worst dB | Angle and channel | Weak >3 | Weak dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| flat-survey | point-survey | 718 | 54.60% | 78 | 8.2579 | 237° HH | 2 | 12.351 | 0.04425 |
| flat-standard | point-standard | 718 | 85.52% | 10 | 6.3651 | 46° HH | 2 | 6.7375 | 0.01987 |
| flat-fine | flat-standard | 714 | 100.00% | 0 | 0.71239 | 178° VV | 0 | 2.9414 | 0.00539 |
| point-standard | point-survey | 718 | 72.42% | 56 | 10.678 | 232° HH | 2 | 8.827 | 0.02833 |
| flat-standard | flat-survey | 714 | 99.44% | 0 | 1.1919 | 132° HH | 2 | 3.2034 | 0.004357 |
| flat-standard | flat-fine | 714 | 100.00% | 0 | 0.71239 | 178° VV | 0 | 2.9414 | 0.005393 |
| flat-survey | flat-fine | 714 | 98.04% | 0 | 1.7959 | 48° HH | 2 | 6.1448 | 0.008624 |

The sensitivity to remeshing depends on the termination. Moving from survey to standard changes 56 samples by over 3 dB through the floor on the pointed model and 0 on the flat model. The largest weak change on the flat model is 3.203 dB. Agreement between these two grids cannot determine the actual shape of the ridge. Use drawings or measurements to choose it and check another resolution.

### Rocket alerts

* flat-survey. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat-standard. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat-fine. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh

### Finer layer preflight

Plan alone took 14.532 s at 189.9 MiB. It has no field score.
The fine run shared the quota intermittently with one or two lower-priority single-thread checks. Compare the layer fields with the same physical termination. A weak standard-to-fine difference close to 3 dB is evidence to keep refining at those angles. The pointed trial cannot substitute for a finer flat cap.
Predicted 201,540 currents, 7233.0 s, 4.954 GB RAM and 11.184 GB scratch.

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
(
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.bevel_wave flat ghost --ghz 1.7 --sides 72 --panels 64 --quality standard --threads 1 || exit
  python -m checks.bevel_wave flat drawn --ghz 1.7 --sides 144 --panels 64 --quality fine --threads 4 || exit
  python -m checks.bevel_wave flat automatic --ghz 1.7 --sides 72 --panels 64 --quality fine --threads 4 --mirror || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.bevel_wave point ghost --ghz 1.7 --sides 72 --panels 64 --quality standard --threads 1 || exit
  python -m checks.bevel_wave point drawn --ghz 1.7 --sides 144 --panels 64 --quality fine --threads 4 || exit
  python -m checks.bevel_wave point automatic --ghz 1.7 --sides 72 --panels 64 --quality fine --threads 4 --mirror || exit
  python -m checks.bevel_wave point automatic --ghz 1.7 --sides 144 --panels 64 --quality fine --threads 4 || exit
) >results/bevel_checks.jsonl
python -c "import numpy as np; from checks.large_pec import load; np.save('scratch/layer-survey-rocket-1.5.npy',load('layer-survey-rocket-1.5','cut_fields.csv')); np.save('scratch/layer-standard-rocket-1.5.npy',load('standard','mesh_layer_fields.csv'))"
(
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"bevel_ratio":3}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --save scratch/bevel-survey-rocket-1.5.npy --compare scratch/layer-survey-rocket-1.5.npy || exit
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4,"bevel_ratio":3}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --save scratch/bevel-standard-rocket-1.5.npy --compare scratch/layer-standard-rocket-1.5.npy || exit
) >results/bevel_rocket.jsonl
(
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"fine","algorithm":"symmetric","threads":4,"bevel_ratio":3,"rank_tolerance":1e-05,"scratch_dir":"scratch","scratch_gb":24,"pack_scratch":true,"leaf_size":1536}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --save scratch/bevel-fine-rocket-1.5.npy --compare scratch/bevel-standard-rocket-1.5.npy --plan || exit
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"fine","algorithm":"symmetric","threads":4,"bevel_ratio":3,"rank_tolerance":1e-05,"scratch_dir":"scratch","scratch_gb":24,"pack_scratch":true,"leaf_size":1536}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --save scratch/bevel-fine-rocket-1.5.npy --compare scratch/bevel-standard-rocket-1.5.npy || exit
) >results/bevel_fine.jsonl
python -m checks.bevel_report --fine --larger --collect
python -m checks.bevel_report --fine --larger
~~~
