# Passive materials with a nonpositive real coefficient

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, one lower-priority thread alongside a larger job, with fresh processes. Time covers the complete solve and power check. Peak process MiB includes the reference calculation.

Use the 100 mm radius sphere at 0.73 GHz. **Solid** uses a regular interior and outgoing exterior spherical expansion. **Layer** uses an 80 mm PEC core and 20 mm of the same material, compared with the exact shell series. Use 48 azimuths and 4 elevations. Both compare all 384 co-polar amplitudes and report peak absolute leakage in the exact cross nulls. **Bi** uses the solid with transmitter (33°, −17°), comparing all 768 amplitudes to an independent vector multipole projection. The radius and layers refer to the ideal geometry. Each input starts with a level-three triangular core.

The largest control change for the solid with a separate multipole projection on three looks was 1.58e-15 m. The largest bistatic control change from order 10 to 13 was 1.22e-15 m.

| Case | εᵣ | μᵣ |
|:---|---:|---:|
| electric | -2.4-0.38j | 1 |
| magnetic | 1 | -2.4-0.38j |
| double | -2.4-0.38j | -1.3-0.19j |
| conductor | 0-3j | 1 |
| foil | -5.2-0.6j | 1 |
| close | -1.08-0.06j | 1 |
| slow | -1.01-0.002j | 1 |
| zero | 0-0.02j | 1 |
| cancel | -2.1-0.3j | -2.09-0.3j |
| near | -1.6-0.04j | -1.1-0.08j |

Use a joint peak for the −40 dB floor. Power is the relative violation of passivity for the sampled incident direction. Complex is the maximum absolute complex field error divided by peak reference amplitude. [All magnitude errors above 1 dB](negative_misses.csv) include weak samples.

## Exploratory settings

Use the survey edge target and minimum 600. In this trial omit the interface-wave guard and accept the finite losses directly. The small mesh triggers the coarse-resolution warning.

| Case | Mode | DOF | s | MiB | Residual | Power | Alerts | Peak m | Main | ≤1 dB | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | solid | 1,536 | 1.943 | 188.3 | 6.5e-15 | 0 | 1 | 0.0648 | 384 | 100.00% | 0 | 0.1682 | 0 | 0 | 0 | 0.02019 | 4.16e-05 |
| magnetic | solid | 1,536 | 3.905 | 184.7 | 6.1e-15 | 0 | 1 | 0.0648 | 384 | 100.00% | 0 | 0.1682 | 0 | 0 | 0 | 0.02019 | 4.16e-05 |
| double | solid | 1,536 | 1.151 | 184.7 | 3.1e-15 | 0 | 1 | 0.03737 | 384 | 100.00% | 0 | 0.1138 | 0 | 0 | 0 | 0.01635 | 6.63e-05 |
| conductor | solid | 1,536 | 1.642 | 188.3 | 3e-15 | 0 | 1 | 0.01866 | 384 | 100.00% | 0 | 0.08306 | 0 | 0 | 0 | 0.02029 | 3.82e-06 |
| foil | solid | 1,536 | 2.179 | 184.7 | 7.9e-15 | 0 | 1 | 0.02551 | 384 | 100.00% | 0 | 0.3176 | 0 | 0 | 0 | 0.08163 | 3.12e-05 |
| close | solid | 1,536 | 2.403 | 184.5 | 3.7e-15 | 0 | 1 | 0.05394 | 384 | 100.00% | 0 | 0.03526 | 0 | 0 | 0 | 0.01071 | 2.49e-05 |
| slow | solid | 1,536 | 1.718 | 184.6 | 7.2e-15 | 0 | 2 | 0.05509 | 384 | 100.00% | 0 | 0.08613 | 0 | 0 | 0 | 0.01565 | 7.84e-05 |
| zero | solid | 1,536 | 1.073 | 184.5 | 5.8e-14 | 0 | 1 | 0.02993 | 384 | 100.00% | 0 | 0.02951 | 0 | 0 | 0 | 0.007633 | 1.82e-06 |
| cancel | solid | 1,536 | 1.195 | 184.7 | 2.1e-15 | 0 | 1 | 0.0001727 | 384 | 4.69% | 134 | 3.688 | 0 | 0 | 0 | 0.5513 | 3.56e-05 |
| near | solid | 1,536 | 1.517 | 184.4 | 7.6e-15 | 0 | 1 | 0.08699 | 384 | 100.00% | 0 | 0.02199 | 0 | 0 | 0 | 0.01433 | 0.000188 |


## Public API

Use standard resolution for solid and survey for bi and layer, all with the regular minimum. Check the local planar dispersion relation. Refuse an excessive tangential index. The sign change itself always generates an alert. The nearly matched case receives an extra warning.

| Case | Mode | DOF | s | MiB | Residual | Power | Alerts | Peak m | Main | ≤1 dB | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | solid | 5,616 | 7.396 | 213.5 | 1.1e-14 | 0 | 1 | 0.0648 | 384 | 100.00% | 0 | 0.1413 | 0 | 0 | 0 | 0.01657 | 4.39e-05 |
| magnetic | solid | 5,616 | 12.671 | 213.4 | 1.1e-14 | 0 | 1 | 0.0648 | 384 | 100.00% | 0 | 0.1413 | 0 | 0 | 0 | 0.01657 | 4.39e-05 |
| double | solid | 5,616 | 10.329 | 213.2 | 4.4e-15 | 0 | 1 | 0.03737 | 384 | 100.00% | 0 | 0.08192 | 0 | 0 | 0 | 0.01127 | 9.14e-05 |
| conductor | solid | 5,616 | 8.002 | 213.1 | 4.5e-15 | 0 | 1 | 0.01866 | 384 | 100.00% | 0 | 0.07474 | 0 | 0 | 0 | 0.01841 | 3.43e-06 |
| foil | solid | 5,616 | 12.767 | 213.3 | 8.8e-15 | 0 | 1 | 0.02551 | 384 | 100.00% | 0 | 0.2772 | 0 | 0 | 0 | 0.07015 | 1.69e-05 |
| close | solid | 5,616 | 9.502 | 213.4 | 9.1e-15 | 0 | 1 | 0.05394 | 384 | 100.00% | 0 | 0.03127 | 0 | 0 | 0 | 0.009895 | 2.66e-05 |
| zero | solid | 5,616 | 9.710 | 213.5 | 8.8e-14 | 0 | 1 | 0.02993 | 384 | 100.00% | 0 | 0.02723 | 0 | 0 | 0 | 0.007199 | 1.34e-06 |
| cancel | solid | 5,616 | 15.670 | 213.2 | 3.3e-15 | 0 | 2 | 0.0001727 | 384 | 82.29% | 0 | 1.484 | 0 | 0 | 0 | 0.2418 | 4.4e-05 |
| near | solid | 5,616 | 8.799 | 213.4 | 7.9e-15 | 0 | 1 | 0.08699 | 384 | 100.00% | 0 | 0.0176 | 0 | 0 | 0 | 0.008312 | 0.000222 |
| electric | bi | 2,376 | 2.313 | 229.7 | 5.7e-15 | 0 | 1 | 0.2039 | 758 | 100.00% | 0 | 0.2174 | 10 | 0 | 0.2919 | 0.00507 | – |
| electric | layer | 1,476 | 2.847 | 87.2 | 5.6e-15 | 0 | 1 | 0.01371 | 384 | 0.00% | 0 | 2.911 | 0 | 0 | 0 | 0.356 | 0.000212 |
| double | bi | 2,376 | 3.680 | 224.6 | 2.8e-15 | 0 | 1 | 0.2557 | 755 | 99.74% | 0 | 1.098 | 13 | 0 | 1.41 | 0.003485 | – |
| double | layer | 1,476 | 3.249 | 87.1 | 2.2e-15 | 0 | 1 | 0.03851 | 384 | 100.00% | 0 | 0.1441 | 0 | 0 | 0 | 0.05552 | 7.42e-05 |
| cancel | bi | 2,376 | 3.201 | 224.6 | 1.5e-15 | 0 | 2 | 0.1857 | 740 | 100.00% | 0 | 0.3228 | 28 | 0 | 0.2441 | 0.003829 | – |
| cancel | layer | 1,476 | 2.794 | 87.2 | 4.4e-15 | 0 | 2 | 0.05537 | 384 | 100.00% | 0 | 0.2428 | 0 | 0 | 0 | 0.03751 | 0.000297 |

* slow solid — Bound interface wave needs 9.90 times free-space resolution. The sign-changing material is outside the validated mesh range. The refusal took 0.262 s and 184.6 MiB. No field exists.

## Finer settings

In row order, repeat the electric layer at standard and fine resolution, then the almost matched solid at fine resolution. Check absolute error and phase. The mesh change improves the layer. The matched solid still has large relative error even at the finest setting. A small algebraic residual or power defect does not bound this error.

| Case | Mode | DOF | s | MiB | Residual | Power | Alerts | Peak m | Main | ≤1 dB | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | layer | 4,104 | 6.265 | 149.8 | 8.1e-15 | 0 | 1 | 0.01371 | 384 | 26.04% | 0 | 1.263 | 0 | 0 | 0 | 0.1664 | 9.46e-05 |
| electric | layer | 8,352 | 40.197 | 349.2 | 9e-15 | 0 | 1 | 0.01371 | 384 | 100.00% | 0 | 0.8327 | 0 | 0 | 0 | 0.1138 | 1.52e-05 |
| cancel | solid | 16,440 | 70.667 | 822.7 | 7.4e-11 | 0 | 2 | 0.0001727 | 384 | 91.67% | 0 | 1.531 | 0 | 0 | 0 | 0.307 | 4.32e-05 |


## Repeat in tools/FULL_WAVE

Raw diagnostics and complex fields for the [pilot](negative_pilot.jsonl) and the [public path](negative_public.jsonl), plus [finer meshes](negative_resolution.jsonl). These single-thread jobs shared the machine, sometimes with each other, and with the large beveled coating and subsequent validation queue.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
names="electric magnetic double conductor foil close slow zero cancel near"
(
for name in $names; do
 nice -n 19 python -m checks.negative "$name" solid || exit
done
) >results/negative_pilot.jsonl
(
for name in $names; do
 nice -n 19 python -m checks.negative "$name" solid --public --quality standard --minimum 2600 || exit
done
for name in electric double cancel; do
 for kind in bi layer; do
  nice -n 19 python -m checks.negative "$name" "$kind" --public --quality survey --minimum 1000 || exit
 done
done
) >results/negative_public.jsonl
(
nice -n 19 python -m checks.negative electric layer --public --quality standard --minimum 2600 || exit
nice -n 19 python -m checks.negative electric layer --public --quality fine --minimum 4800 || exit
nice -n 19 python -m checks.negative cancel solid --public --quality fine --minimum 4800 || exit
) >results/negative_resolution.jsonl
python -m checks.negative_report
python -m unittest checks.test_negative checks.test_material_bands
~~~
