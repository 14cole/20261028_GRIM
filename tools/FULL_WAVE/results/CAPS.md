# Closing a physical layer over a ridge

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One process per run. t1 ran at reduced priority with a separate large baseline job. t4 uses four native and BLAS workers with brief checks sharing the host. Time includes meshing, the Maxwell solve and scoring. MiB is peak process RSS. See [the basis and checks](../METHOD.md#prisms-for-metal-backed-layers).

Use the [flat bicone and finned rocket](BEVEL.md) at 1.7 and 1.5 GHz respectively for comparisons. The number after flat counts sides of the input polygon. The smallest polygons also use minimum 144. G64 is the GHOST meridian calculation. At each of 181 polar angles test VV and HH against the smooth bicone. Rocket controls are full interface calculations in the same legacy mesh ordering on the 360-angle equator. They are mesh comparisons with no absolute truth. Larger rocket plans use current ordering. An h specifies tangential spacing in air wavelengths. That can miss waves in the layer. d is the number of intervals through 2 mm and p the exponent in the first tangential lift. The changed cells include neighbors sharing the new traces.

## Complete sweeps

| Test | Unknowns | Cells | Collapsed | Changed | s | MiB | Residual | Interior max | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flat24-survey-d1p1-t1 | 2,354 | 672 | 192 | 288 | 4.00 | 85.8 | 1.344e-05 | 0.1716 | 2.821e-18 |

## Difference in field

Split the reference at −40 dB. ΔF is the maximum complex discrepancy divided by the peak reference magnitude. [Every error above 1 dB](cap_misses.csv).

| Test | Control | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | ΔF |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| flat24-survey-d1p1-t1 | G64 | 337 | 64.69% | 10 | 3.5750 | 25 | 0 | 1.6294 | 0.02579 |

## Plans only

The elapsed time and peak RSS apply to preflight. Other numbers are estimates.

| Test | Plan s | MiB | Unknowns | Estimate s | RAM GB | Budget GB | Disk GB |
|:---|---:|---:|---:|---:|---:|---:|---:|
| rocket1.5-survey-d1p2-t1 | 10.19 | 141.9 | 46,006 | 528.4 | 1.547 | 6.846 | 1.302 |

## Warnings and refusals

* flat24-survey-d1p1-t1. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* flat24-survey-d1p1-t1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* flat24-survey-d1p1-t1. Exterior fields fail to cancel inside the body (maximum 0.172 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket1.5-h0.24-d1p2-t1 refused after 3.18 s, 95.0 MiB. Remeshed bevel no longer follows the original ridge. Refine or draw explicit interfaces
* rocket1.5-survey-d1p2-t1. Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh

## Reproduce

First regenerate [the beveled reference fields](BEVEL.md) or use their archived CSV. Raw amplitudes and diagnostics in [cap_smoke](cap_smoke.jsonl).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.cap_trials flat survey 1 1 --sides 24 --ghz 1.7 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","minimum":144}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --plan --free 0.24 --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  nice -n 19 python -m checks.cap_trials rocket survey 1 2 --sides 72 --ghz 1.5 --plan --options '{"quality":"survey","bevel_ratio":3.0,"threads":1,"algorithm":"symmetric","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
) >results/cap_smoke.jsonl
python -m checks.cap_report
~~~
