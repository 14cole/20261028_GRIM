# A spatial profile between all sampled cell centers

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker within a shared four-core quota. Fresh processes. Time the complete solve. MiB is peak process memory including input. The volume is a cube centered at the origin with side 100 mm. At 0.6 GHz all but the middle 5 mm along z has the properties of air. Specify a piecewise linear profile with 10 nm transitions on its two faces. Use the middle values below.

| Case | εᵣ | μᵣ |
|:---|---:|---:|
| electric | 2.5-0.12j | 1 |
| magnetic | 1 | 2.5-0.12j |
| both | 3.1-0.2j | 1.44-0.06j |

The volume uses 6 then 10 cells per side. Both center sets miss the band. **Center** is the earlier implementation. **Mean** and **laminate** use the known occupied fraction of each cell, ignoring the ramps. Mean takes an arithmetic average. Laminate uses the harmonic mean for the normal component and arithmetic mean for tangential components. All volume trials disable extrapolation.

**Surface** solves an explicit 100 × 100 × 5 mm block with sharp jumps by coupled electric and magnetic surface equations. Use the higher quadrature case with minimum 2,400 as the control, and check it at minimum 800. This is a different equation on a slightly different physical profile. Its error is unknown. The number on a volume row is the starting grid count. Alerts refer to the returned fine grid. [Pilot](slab_pilot.jsonl).

**Public** uses the actual tabulated profile and both ramps. Axis, NPZ and function inputs describe the same medium at `c00134f`. The function path now includes [adaptive probes](MOVED.md). [Records](slab_public.jsonl).

Each comparison has 32 co-polar samples, all through the −40 dB floor. Complex and cross are the largest absolute differences from the control divided by its co-polar peak. At an exact computed zero against a nonzero control, the absolute dB difference is infinite. [Every co-polar sample](slab_errors.csv).

| Case | s | MiB | Alerts | Residual | Peak m | ≤1 dB | >3 dB | Worst dB | Complex | Cross |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric axis center 6 | 0.691 | 70.9 | 0 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00181 |
| electric axis mean 6 | 0.582 | 70.9 | 1 | 9.35e-08 | 0.00088255 | 20 | 8 | 5.2823 | 0.3015 | 0.00067 |
| electric axis laminate 6 | 0.962 | 71.2 | 0 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.017568 | 0.000667 |
| electric sharp surface 800 | 2.811 | 99.5 | 1 | 1.33e-14 | 0.00087135 | 32 | 0 | 0.0065 | 0.00042339 | 2.41e-05 |
| electric sharp surface 2400 | 21.773 | 307.1 | 0 | 1.76e-13 | 0.00087148 | 32 | 0 | 0.0000 | 0 | 0 |
| electric axis public 6 | 1.178 | 71.2 | 1 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.01757 | 0.000667 |
| electric npz public 6 | 0.784 | 71.1 | 1 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.01757 | 0.000667 |
| electric call public 6 | 0.163 | 71.0 | 2 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00181 |
| electric axis public 9 | 3.000 | 82.1 | 1 | 1.72e-07 | 0.0008734 | 32 | 0 | 0.0583 | 0.0024117 | 0.000102 |
| electric axis public 12 | 6.713 | 99.1 | 1 | 1.96e-07 | 0.00087809 | 32 | 0 | 0.1138 | 0.0077758 | 0.000296 |
| magnetic axis center 6 | 0.268 | 71.4 | 0 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00181 |
| magnetic axis mean 6 | 1.027 | 72.0 | 1 | 9.35e-08 | 0.00088255 | 20 | 8 | 5.2823 | 0.3015 | 0.00067 |
| magnetic axis laminate 6 | 0.955 | 71.9 | 0 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.017568 | 0.000667 |
| magnetic sharp surface 800 | 1.757 | 99.3 | 1 | 1.66e-14 | 0.00087135 | 32 | 0 | 0.0065 | 0.00042339 | 2.41e-05 |
| magnetic sharp surface 2400 | 15.953 | 307.0 | 0 | 2.01e-14 | 0.00087148 | 32 | 0 | 0.0000 | 0 | 0 |
| magnetic axis public 6 | 1.672 | 71.7 | 1 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.01757 | 0.000667 |
| magnetic npz public 6 | 1.609 | 72.3 | 1 | 5.76e-08 | 0.00088241 | 32 | 0 | 0.2000 | 0.01757 | 0.000667 |
| magnetic call public 6 | 0.110 | 71.1 | 2 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00181 |
| magnetic axis public 9 | 5.754 | 89.5 | 1 | 1.72e-07 | 0.0008734 | 32 | 0 | 0.0583 | 0.0024117 | 0.000102 |
| magnetic axis public 12 | 11.353 | 117.9 | 1 | 1.96e-07 | 0.00087809 | 32 | 0 | 0.1138 | 0.0077758 | 0.000296 |
| both axis center 6 | 0.138 | 71.2 | 0 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00317 |
| both axis mean 6 | 1.099 | 72.3 | 2 | 5.2e-08 | 0.00095308 | 20 | 8 | 10.9808 | 0.4131 | 0.0011 |
| both axis laminate 6 | 1.017 | 71.8 | 0 | 3.02e-08 | 0.00095775 | 32 | 0 | 0.6370 | 0.02964 | 0.0011 |
| both sharp surface 800 | 2.205 | 99.4 | 1 | 1.23e-14 | 0.00093553 | 32 | 0 | 0.0124 | 0.00053114 | 3.82e-05 |
| both sharp surface 2400 | 17.720 | 307.3 | 0 | 8.8e-13 | 0.00093577 | 32 | 0 | 0.0000 | 0 | 0 |
| both axis public 6 | 3.332 | 72.2 | 2 | 3.02e-08 | 0.00095776 | 32 | 0 | 0.6369 | 0.029642 | 0.0011 |
| both npz public 6 | 3.271 | 72.4 | 2 | 3.02e-08 | 0.00095776 | 32 | 0 | 0.6369 | 0.029642 | 0.0011 |
| both call public 6 | 0.129 | 71.4 | 3 | 0 | 0 | 0 | 32 | ∞ | 1 | 0.00317 |
| both axis public 9 | 5.719 | 89.5 | 2 | 1.91e-07 | 0.00093778 | 32 | 0 | 0.1762 | 0.0033087 | 0.000157 |
| both axis public 12 | 14.691 | 117.3 | 2 | 1.94e-07 | 0.0009469 | 32 | 0 | 0.3459 | 0.012683 | 0.000473 |


## Repeat in tools/FULL_WAVE

Run the pilot on the revision `b4f9ec2`. Use `c00134f` for the public comparison and the current revision for scoring.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
nice -n 19 python -m checks.subcell electric center 6 --verify || exit
nice -n 19 python -m checks.subcell electric mean 6 --verify || exit
nice -n 19 python -m checks.subcell electric laminate 6 --verify || exit
nice -n 19 python -m checks.subcell electric surface 800 || exit
nice -n 19 python -m checks.subcell electric surface 2400 || exit
nice -n 19 python -m checks.subcell magnetic center 6 --verify || exit
nice -n 19 python -m checks.subcell magnetic mean 6 --verify || exit
nice -n 19 python -m checks.subcell magnetic laminate 6 --verify || exit
nice -n 19 python -m checks.subcell magnetic surface 800 || exit
nice -n 19 python -m checks.subcell magnetic surface 2400 || exit
nice -n 19 python -m checks.subcell both center 6 --verify || exit
nice -n 19 python -m checks.subcell both mean 6 --verify || exit
nice -n 19 python -m checks.subcell both laminate 6 --verify || exit
nice -n 19 python -m checks.subcell both surface 800 || exit
nice -n 19 python -m checks.subcell both surface 2400 || exit
) >results/slab_pilot.jsonl
(
nice -n 19 python -m checks.subcell electric public 6 --verify || exit
nice -n 19 python -m checks.subcell electric public 6 --verify --source npz || exit
nice -n 19 python -m checks.subcell electric public 6 --verify --source call || exit
nice -n 19 python -m checks.subcell electric public 9 --verify || exit
nice -n 19 python -m checks.subcell electric public 12 --verify || exit
nice -n 19 python -m checks.subcell magnetic public 6 --verify || exit
nice -n 19 python -m checks.subcell magnetic public 6 --verify --source npz || exit
nice -n 19 python -m checks.subcell magnetic public 6 --verify --source call || exit
nice -n 19 python -m checks.subcell magnetic public 9 --verify || exit
nice -n 19 python -m checks.subcell magnetic public 12 --verify || exit
nice -n 19 python -m checks.subcell both public 6 --verify || exit
nice -n 19 python -m checks.subcell both public 6 --verify --source npz || exit
nice -n 19 python -m checks.subcell both public 6 --verify --source call || exit
nice -n 19 python -m checks.subcell both public 9 --verify || exit
nice -n 19 python -m checks.subcell both public 12 --verify || exit
) >results/slab_public.jsonl
python -m checks.subcell_report --public
~~~
