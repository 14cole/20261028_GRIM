# Sensitivity of a resolved 2 mm coating on fins

Linux x64, AMD EPYC 9V74 80-Core Processor, four native and BLAS workers on a four-core quota. One fresh process for each 1.5 GHz sweep of 360 equatorial azimuths. Unit-amplitude incidence on the 100 inch GRIM assembly rocket with a PEC core and a 2 mm layer of εr = 2.72 − 0.08j, μr = 1.15 − 0.02j. The generator here accepts ideal sharp miters as long as 12 layer thicknesses. The normal default would reject that geometry. The [miter tests](MITER.md) explain the reason. The wall time includes mesh and sweep. MiB is peak RSS through the solve. The earlier case shared the CPU with other work. The local cap tests overlapped short, lower-priority data and meshing checks. The standard run and later controls overlapped short, lower-priority unit tests and numerical checks.

## Hold the piecewise planar geometry fixed

Start with the original edge order and the same survey surface. After calculating the paired offsets, bisect any long edge of either surface on both. Use the same midpoint interpolation of the vertex displacement and complete pairs of marked edges so each triangle has zero, one or three splits. The cap is a multiple of the target edge in the material. A split preserves every original plane. Earlier predates the paired splits. Cap1.85 is the original [packed diagonal run](CUTS.md) with the ordinary limit. Cap3.5 tests the later implementation with a loose enough cap to avoid splitting. The first series uses compressed symmetric factors with a local target of 1e−5. Changing quality from survey would also change the original surface mesh. The interior points can differ between meshes.

| Run | Quality | Currents | s | MiB | Residual | Interior max | Cross m | Subdivision |
|:---|:---|---:|---:|---:|---:|---:|---:|:---|
| earlier | survey | 56,772 | 259.08 | 1246.3 | 1.078e-05 | 0.006773 | 2.726e-16 | None |
| cap1.85 | survey | 56,844 | 134.64 | 1541.1 | 1.04e-05 | 0.06989 | 2.712e-16 | Added 8 paired edge midpoints. Longest edge 0.048907 m before and 0.038932 m after |
| cap3.5 | survey | 56,772 | 127.03 | 1517.0 | 1.127e-05 | 0.006773 | 2.726e-16 | None |
| cap1.5 | survey | 57,492 | 126.84 | 1603.6 | 1.383e-05 | 0.005398 | 2.446e-16 | Added 80 paired edge midpoints. Longest edge 0.048907 m before and 0.034922 m after |
| standard | standard | 86,544 | 256.21 | 1740.9 | 1.392e-05 | 0.002046 | 3.153e-16 | None |
| rules | survey | 56,844 | 268.92 | 1387.9 | 1.217e-05 | 0.06992 | 2.711e-16 | Added 8 paired edge midpoints. Longest edge 0.048907 m before and 0.038932 m after |
| tight | survey | 56,844 | 150.45 | 2579.4 | 1.27e-06 | 0.06989 | 2.712e-16 | Added 8 paired edge midpoints. Longest edge 0.048907 m before and 0.038932 m after |
| closer | standard | 128,736 | 347.92 | 2177.0 | 1.524e-05 | 0.001162 | 2.203e-16 | None |

## Complete angular checks

Compare every unique pair. The second run supplies the joint co-polar peak and the error denominator. Weak is below −40 dB. The two cross-polar channels vanish by symmetry on this cut. See the [new fields](mesh_layer_fields.csv), [historical fields](cut_fields.csv) and [all differences above 1 dB](mesh_layer_misses.csv). A large difference does not establish which mesh is closer to the physical solution. Swapping the run and the control can move a sample across the reporting floor.

| Run | Versus | Through | Within 1 dB | >3 | Worst dB | Az, channel | Weak >3 | Weak dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| cap1.85 | earlier | 718 | 98.61% | 2 | 3.86629 | 36° VV | 2 | 4.74326 | 0.0070744 |
| cap3.5 | earlier | 718 | 100.00% | 0 | 0.000289846 | 36° VV | 0 | 0.000841345 | 1.312e-06 |
| cap1.5 | earlier | 718 | 98.61% | 0 | 1.52425 | 303° HH | 0 | 2.14511 | 0.0056571 |
| standard | earlier | 718 | 72.42% | 56 | 10.6785 | 232° HH | 2 | 8.827 | 0.028333 |
| rules | earlier | 718 | 98.61% | 2 | 3.87483 | 36° VV | 2 | 4.76498 | 0.0070092 |
| tight | earlier | 718 | 98.61% | 2 | 3.86625 | 36° VV | 2 | 4.74381 | 0.0070742 |
| closer | earlier | 718 | 62.12% | 60 | 10.3667 | 46° HH | 2 | 9.07171 | 0.033307 |
| cap3.5 | cap1.85 | 716 | 98.88% | 0 | 2.79578 | 145° VV | 4 | 4.7441 | 0.0070834 |
| cap1.5 | cap1.85 | 716 | 98.32% | 0 | 2.60177 | 143° VV | 2 | 3.59714 | 0.0068412 |
| standard | cap1.85 | 716 | 71.79% | 56 | 10.4523 | 232° HH | 4 | 4.08374 | 0.022295 |
| rules | cap1.85 | 716 | 100.00% | 0 | 0.124867 | 255° HH | 0 | 0.0217208 | 0.00022425 |
| tight | cap1.85 | 716 | 100.00% | 0 | 0.000372848 | 37° VV | 0 | 0.000552926 | 1.025e-06 |
| closer | cap1.85 | 716 | 63.69% | 62 | 11.2094 | 134° HH | 4 | 6.39602 | 0.026857 |
| cap1.5 | cap3.5 | 718 | 98.61% | 0 | 1.52427 | 303° HH | 0 | 2.14595 | 0.0056569 |
| standard | cap3.5 | 718 | 72.42% | 56 | 10.6787 | 232° HH | 2 | 8.82784 | 0.028333 |
| rules | cap3.5 | 718 | 98.61% | 2 | 3.87454 | 36° VV | 2 | 4.76582 | 0.0070089 |
| tight | cap3.5 | 718 | 98.61% | 2 | 3.86596 | 36° VV | 2 | 4.74465 | 0.0070739 |
| closer | cap3.5 | 718 | 62.12% | 60 | 10.3667 | 134° HH | 2 | 9.07255 | 0.033307 |
| standard | cap1.5 | 716 | 75.42% | 52 | 9.21569 | 232° HH | 4 | 6.92951 | 0.023532 |
| rules | cap1.5 | 716 | 98.32% | 2 | 3.60567 | 144° VV | 0 | 2.61987 | 0.0068171 |
| tight | cap1.5 | 716 | 98.32% | 2 | 3.59709 | 144° VV | 0 | 2.5987 | 0.0068282 |
| closer | cap1.5 | 716 | 67.60% | 58 | 10.3096 | 134° HH | 4 | 8.24388 | 0.028435 |
| rules | standard | 718 | 71.59% | 58 | 4.93869 | 134° HH | 2 | 10.4787 | 0.022094 |
| tight | standard | 718 | 71.59% | 58 | 4.93698 | 134° HH | 2 | 10.4525 | 0.022151 |
| closer | standard | 718 | 96.94% | 2 | 6.27249 | 46° HH | 0 | 0.699126 | 0.0063879 |
| tight | rules | 716 | 100.00% | 0 | 0.124783 | 255° HH | 0 | 0.0211679 | 0.00022415 |
| closer | rules | 716 | 63.69% | 62 | 11.2112 | 134° HH | 4 | 6.40456 | 0.026885 |
| closer | tight | 716 | 63.69% | 62 | 11.2095 | 134° HH | 4 | 6.39598 | 0.026857 |

## Interpreting the change of size

The standard run moved 56 co-polar samples by over 3 dB through the earlier floor. The largest change was 10.678 dB. Using the revised survey basis as denominator instead gives 56 misses and 10.452 dB. The higher global resolution changes the sampled miter field and both approximating surfaces. Local bisections alone cannot test this effect. The small residual and interior maximum in the standard run are insufficient to accept this geometry. Require an independent coating description at the sharp tip and a refinement study.

## Integration and factor controls

Both tests start from cap1.85 with the same paired splits. Rules selects the higher interaction quadrature without changing mesh, factor tolerance, clearances or excitation settings. Tight uses the original quadrature, double precision, direct right-hand sides and a local factor target of 2e−6. These are checks of sensitivity. Neither supplies an exact field.

* Rules moved 0 through-floor samples by over 3 dB. The worst changes were 0.12487 dB through the floor and 0.021721 dB below it.
* Tight moved 0 through-floor samples by over 3 dB. The worst changes were 0.00037285 dB through the floor and 0.00055293 dB below it.

## A second global refinement

Closer uses the standard interaction rules with a shorter side target and stronger edge grading. This changes the miter geometry again. Relative to standard, 2 samples change by over 3 dB through its floor with worst change 6.272 dB. The worst weak change is 0.6991 dB. The worst through-floor look is 46° HH. This long-miter case remains unresolved. The much smaller fixed-surface changes under integration and factor tests do not account for the error introduced by changing the mesh and tip.

## Alerts

* earlier. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* cap1.85. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* cap3.5. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* cap1.5. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* standard. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rules. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* tight. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* closer. Long coating miter at a sharp edge. Check the modeled tip against the physical part

## Reproduce

Use the full GRIM checkout. The first two stored controls are in [CUTS](CUTS.md) and [COATING](COATING.md). The earlier array is needed for the online comparisons. Restore it directly from the committed CSV. To use only committed data run the final command without `--collect`.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -c "from checks.large_pec import load; import numpy as np; np.save('scratch/layer-survey-rocket-1.5.npy',load('layer-survey-rocket-1.5','cut_fields.csv'))"
(
  python -m checks.miter_control --cap 3.5 rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","miter_limit":12,"threads":4}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-cap3.5-rocket-1.5.npy || exit
  python -m checks.miter_control --cap 1.5 rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","miter_limit":12,"threads":4}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-cap1.50-rocket-1.5.npy || exit
) >results/miter_caps.jsonl
(
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"standard","algorithm":"symmetric","miter_limit":12,"threads":4,"scratch_dir":"scratch","cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-standard-rocket-1.5.npy || exit
) >results/layer_standard.jsonl
(
  python -m checks.miter_control --cap 1.85 --strong rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-rules-rocket-1.5.npy || exit
  python -m checks.miter_control --cap 1.85 rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"rank_tolerance":2e-06,"precision":"double","compress_rhs":false}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-tight-rocket-1.5.npy || exit
  python -m checks.legacy_measure rocket 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4,"miter_limit":12,"spacing":0.142,"grading":0.58,"scratch_dir":"scratch","cache_waves":true,"leaf_size":2048}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}' --compare scratch/layer-survey-rocket-1.5.npy --save scratch/layer-closer-rocket-1.5.npy || exit
) >results/layer_higher.jsonl
python -m checks.layer_mesh_report --collect results/miter_caps.jsonl results/layer_standard.jsonl results/layer_higher.jsonl
~~~
