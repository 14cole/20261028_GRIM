# Interior continuation and a hard impedance

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker with one BLAS thread on a four-core quota shared with the larger calculations. Time is the sum of solver wall times within the group. Memory is the process high-water mark in MiB and can include preceding cases. For a sphere of radius 0.1 m evaluate 36 azimuths 10° apart at elevations 0° and 27°. Test both copolarized amplitudes directly against the spherical series at every frequency. Both channels have the same exact nonzero magnitude at each frequency. The cross channels should vanish. Report maximum leakage in meters. Use the supplied faceted ball as input. Its geometry and the remeshing approximation both affect agreement with a smooth sphere. No frequency interpolation is used.

## Through the discrete metal pole

The center comes from the discrete eigenproblem in checks.resonance. The bare metal electric and combined equations keep the same 576 currents. The other cases can remesh as the frequency varies. Film means the local skin impedance 1 + 310j ohms. The solid and layer have εᵣ = 2.7 − 0.002j and μᵣ = 1.17 − 0.001j. The physical layer is 12 mm thick, backed by metal. The search locates a pole of the metal integral equation. These frequencies need not coincide with the most sensitive frequencies of each other problem. Interior field is the maximum over the continuation probes, normalized by the unit incident amplitude. Complex error is the maximum absolute error relative to the exact field at the same frequency.

| Model | Currents | Samples | Wall s | MiB | Interior | Residual | Worst dB | GHz | Az, el, pol | Complex | Cross m | Warnings |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|
| Electric | 576 | 2736 | 13.77 | 70.2 | 19.91 | 1.42e-14 | 0.46934 | 1.3195957 | -130, 0, VV | 0.0722 | 0.00124 | 19 / 19 |
| Combined | 576 | 2736 | 18.80 | 70.3 | 0.014442 | 3.1e-15 | 0.46261 | 1.3195957 | -130, 0, VV | 0.06844 | 0.00124 | 0 / 19 |
| Film | 1320–1368 | 2736 | 40.23 | 76.1 | 0.12013 | 5.8e-15 | 1.7001 | 1.3195957 | -90, 27, HH | 0.1796 | 0.00207 | 19 / 19 |
| Solid | 2256–2304 | 2736 | 114.04 | 104.1 | 0.0011728 | 4.55e-15 | 0.097835 | 1.3195957 | -170, 0, HH | 0.02226 | 6.54e-05 | 0 / 19 |
| Layer | 2628–2916 | 2736 | 183.16 | 125.6 | 0.001824 | 2.13e-14 | 0.26671 | 1.3185957 | -140, 0, VV | 0.03398 | 0.000153 | 0 / 19 |

A small linear residual and apparently accurate backscatter coexist with a large nonphysical interior field at the pole. Only the electric-only run produced that large excursion. The hard film carries a warning about surface waves. The raw logs include the full warning texts and worst directions for each frequency.

## Near a minimum of the impedance sphere

Zoom in on a local minimum of the same film series. Compare the smaller mesh to the standard area target. The incident-field consistency check alone is not a bound on phase or on error in the weaker scattered wave. Even where the magnitude passes, inspect the complex error.

| Model | Currents | Samples | Wall s | MiB | Interior | Residual | Worst dB | GHz | Az, el, pol | Complex | Cross m | Warnings |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|
| Film minimum 400 | 1152 | 1296 | 20.33 | 73.2 | 0.095698 | 4.87e-15 | 2.1304 | 1.2150000 | -130, 0, HH | 0.3888 | 0.00231 | 9 / 9 |
| Film minimum 2600 | 5616 | 1296 | 40.65 | 205.8 | 0.068414 | 2.13e-14 | 0.60802 | 1.2150000 | -120, 0, VV | 0.1227 | 0.000122 | 9 / 9 |

## Reproduce from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.probe_sweep --threads 1 --minimum 400 --start 1.31059574154 --stop 1.31959574154 --count 19 >results/probe_band.jsonl
for m in 400 2600; do
  nice -n 15 python -m checks.probe_sweep --threads 1 --minimum "$m" --start 1.175 --stop 1.215 --count 9 --names film || exit
done >results/probe_skin.jsonl
python -m checks.probe_report
```
