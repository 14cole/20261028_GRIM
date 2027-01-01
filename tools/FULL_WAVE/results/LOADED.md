# Finned body with uniform impedance on both solvers

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Four native and BLAS threads. One fresh process per case. The historical [fine](COATING.md) control and several later runs shared the host with other work. The later comparators overlapped low-priority volume sweeps and development checks. Use ratios across runs as observations under different loads. The 100 inch assembly at 1.5 GHz has a uniform 100 + 15j Ω exterior impedance. Comparison versions are external at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`, revised at `e84b8b4638921963881225dba30fc8de76e9ad83`, sharp at `852b41e3eb7cfc5d68d114abf6c00bdba8b81469`. Each expects Z divided by 376.730313668 Ω at label 1. Check the label on every panel after remeshing. Apply its own size rule and surface wave factor. FULL_WAVE receives impedance in ohms. Neither model resolves a dielectric layer.

Use 360 equatorial monostatic directions with VV and HH. Cross-polarization vanishes in the exact geometry. The external code supplies one cross channel. Keep [the full amplitudes](loaded_fields.csv) and [every change above 1 dB](loaded_misses.csv). Reference fields are numerical. Both fine controls are from FULL_WAVE, so common errors could bias the results. A smaller discrepancy does not prove higher physical accuracy.

## Budget of the comparison solver

The planning calls build the actual matrix layout and stop before assembly. Seconds and peak MiB include preflight only, with no field score. The 11 GiB guard belongs to the harness on the 16 GiB test host.

| Version | GHz | Side m | Unknowns | Plan s | MiB | Estimated GiB | Over guard |
|:---|---:|---:|---:|---:|---:|---:|:---|
| external | 1.5 | 0.032854 | 22,686 | 0.956 | 76.9 | 4.766 | no |
| external | 3 | 0.021985 | 48,312 | 2.495 | 82.8 | 18.932 | yes |
| external | 4 | 0.016489 | 70,686 | 2.615 | 85.4 | 39.303 | yes |
| revised | 1.5 | 0.032854 | 27,012 | 3.096 | 77.4 | 6.471 | no |
| revised | 3 | 0.021985 | 54,438 | 7.001 | 82.3 | 23.768 | yes |
| revised | 4 | 0.016489 | 78,000 | 10.688 | 87.3 | 47.580 | yes |
| sharp | 1.5 | 0.032854 | 26,802 | 2.694 | 77.0 | 6.382 | no |
| sharp | 3 | 0.021985 | 54,120 | 7.437 | 82.3 | 23.504 | yes |
| sharp | 4 | 0.016489 | 77,646 | 6.035 | 87.2 | 47.161 | yes |

## Compared with highRim

The band reaches −40 dB relative to the joint control peak. Time includes remeshing, assembly, factorization, all fields and scoring. Report process CPU time when available. Peak memory is process RSS. Give the external time divided by FULL_WAVE time only when all six [matched criteria](MATCHED.md) are at least as accurate. The control is excluded from the ratio. ΔF / peak includes phase.

| Label | Method | Currents | Wall s | CPU s | MiB | Speed | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| external | external | 22,686 | 188.52 | 745.87 | 4438.6 | – | 646 | 91.33% | 4 | 3.621 | 74 | 8 | 10.41 | 0.008095 | 0.0001634 |
| default | dense | 20,496 | 14.72 | – | 1068.2 | external 12.80× | 646 | 96.90% | 0 | 2.037 | 74 | 4 | 4.458 | 0.004526 | 2.565e-16 |
| rim | symmetric | 29,088 | 23.85 | – | 609.6 | – | 646 | 100.00% | 0 | 0.9113 | 74 | 10 | 8.487 | 0.003129 | 2.154e-16 |
| denseRim | dense | 29,088 | 35.91 | – | 1989.3 | – | 646 | 100.00% | 0 | 0.9113 | 74 | 10 | 8.486 | 0.003129 | 2.154e-16 |
| splitRim | symmetric | 37,272 | 31.58 | – | 818.0 | external 5.97×, sharp 23.40× | 646 | 100.00% | 0 | 0.8172 | 74 | 0 | 2.946 | 0.002191 | 2.087e-16 |
| highRim | symmetric | 73,560 | 125.45 | – | 1709.3 | – | 646 | 100.00% | 0 | 0 | 74 | 0 | 0 | 0 | 1.54e-16 |
| revised | external | 27,012 | 745.70 | 2319.99 | 6160.2 | – | 646 | 100.00% | 0 | 0.9905 | 74 | 1 | 11.32 | 0.002162 | 0.000157 |
| sharp | external | 26,802 | 739.01 | 2288.01 | 6027.7 | – | 646 | 100.00% | 0 | 0.9893 | 74 | 2 | 9.201 | 0.002278 | 0.0001458 |
| fine | symmetric | 38,856 | 137.98 | – | 868.9 | – | 646 | 100.00% | 0 | 0.8178 | 74 | 2 | 6.776 | 0.001965 | 1.971e-16 |

## Compared with fine

The band reaches −40 dB relative to the joint control peak. Time includes remeshing, assembly, factorization, all fields and scoring. Report process CPU time when available. Peak memory is process RSS. Give the external time divided by FULL_WAVE time only when all six [matched criteria](MATCHED.md) are at least as accurate. The control is excluded from the ratio. ΔF / peak includes phase.

| Label | Method | Currents | Wall s | CPU s | MiB | Speed | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| external | external | 22,686 | 188.52 | 745.87 | 4438.6 | – | 648 | 93.21% | 1 | 3.027 | 72 | 10 | 11.46 | 0.00686 | 0.0001634 |
| default | dense | 20,496 | 14.72 | – | 1068.2 | external 12.80× | 648 | 97.84% | 0 | 1.565 | 72 | 4 | 7.4 | 0.003655 | 2.565e-16 |
| rim | symmetric | 29,088 | 23.85 | – | 609.6 | external 7.90× | 648 | 100.00% | 0 | 0.9215 | 72 | 10 | 9.067 | 0.002826 | 2.154e-16 |
| denseRim | dense | 29,088 | 35.91 | – | 1989.3 | external 5.25× | 648 | 100.00% | 0 | 0.9215 | 72 | 10 | 9.066 | 0.002826 | 2.154e-16 |
| splitRim | symmetric | 37,272 | 31.58 | – | 818.0 | external 5.97×, revised 23.61×, sharp 23.40× | 648 | 100.00% | 0 | 0.5494 | 72 | 4 | 5.813 | 0.001708 | 2.087e-16 |
| highRim | symmetric | 73,560 | 125.45 | – | 1709.3 | external 1.50×, revised 5.94×, sharp 5.89× | 648 | 100.00% | 0 | 0.8178 | 72 | 2 | 6.776 | 0.001965 | 1.54e-16 |
| revised | external | 27,012 | 745.70 | 2319.99 | 6160.2 | – | 648 | 99.54% | 0 | 1.223 | 72 | 5 | 11.73 | 0.002983 | 0.000157 |
| sharp | external | 26,802 | 739.01 | 2288.01 | 6027.7 | – | 648 | 99.38% | 0 | 1.22 | 72 | 5 | 9.639 | 0.003006 | 0.0001458 |
| fine | symmetric | 38,856 | 137.98 | – | 868.9 | – | 648 | 100.00% | 0 | 0 | 72 | 0 | 0 | 0 | 1.971e-16 |

## Sensitivity to the choice of control

Rim and denseRim change the factor while keeping the same finely graded rim. Their errors agree closely, even below the floor. SplitRim uses shorter bulk edges and more grading. Against highRim the largest weak change on splitRim is 2.946 dB. Against fine, which omits explicit rim refinement and uses another bulk target, it is 5.813 dB. A single comparison would give a misleading pass or fail for those low returns. Retain both.

## Checks

The projection residual on a compressed run is a sample of the linear error. Interior is the largest sampled continuation of the exterior electric field inside the solid relative to the incident field.

| Label | Target m | Rims | Residual | Interior | Alerts |
|:---|---:|---:|---:|---:|:---|
| default | 0.03498 | 0 | 9.97e-13 | 0.03821 | – |
| rim | 0.03198 | 112 | 1.4e-06 | 0.02987 | – |
| denseRim | 0.03198 | 112 | 1.38e-11 | 0.02987 | – |
| splitRim | 0.02838 | 112 | 1.7e-06 | 0.02654 | – |
| highRim | 0.02079 | 112 | 1.56e-06 | 0.0121 | – |
| fine | 0.02638 | 0 | 1.14e-06 | 0.01871 | – |

## Reproduce from tools/FULL_WAVE

Follow [the external setup](../METHOD.md) and prepare the fine fields following [COATING.md](COATING.md). Omit `--collect` when rescoring the archive.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for g in 1.5 3 4; do python -m checks.loaded_baseline --ghz "$g" --plan || exit; done >results/loaded_baseline_plan.jsonl
for g in 1.5 3 4; do python -m checks.loaded_baseline --revised --ghz "$g" --plan || exit; done >results/loaded_revised_plan.jsonl
for g in 1.5 3 4; do python -m checks.loaded_baseline --sharp --ghz "$g" --plan || exit; done >results/loaded_sharp_plan.jsonl
(
  python -m checks.loaded_baseline --ghz 1.5 || exit
  python -m checks.coated_suite loaded default --ghz 1.5 --reference fine --options '{"quality":"standard","algorithm":"auto","threads":4}' || exit
  python -m checks.coated_suite loaded rim --ghz 1.5 --reference fine --options '{"quality":"standard","algorithm":"symmetric","threads":4,"fin_refine":true}' || exit
  python -m checks.coated_suite loaded denseRim --ghz 1.5 --reference fine --options '{"quality":"standard","algorithm":"dense","threads":4,"fin_refine":true}' || exit
  python -m checks.coated_suite loaded splitRim --ghz 1.5 --reference fine --options '{"quality":"standard","algorithm":"symmetric","threads":4,"fin_refine":true,"spacing":0.142,"grading":0.58}' || exit
  python -m checks.coated_suite loaded highRim --ghz 1.5 --reference fine --options '{"quality":"fine","algorithm":"symmetric","threads":4,"fin_refine":true,"spacing":0.104,"grading":0.47,"rank_tolerance":4e-06}' || exit
) >results/loaded_compare.jsonl
(
  python -m checks.loaded_baseline --ghz 1.5 --revised || exit
) >results/loaded_revised.jsonl
(
  python -m checks.loaded_baseline --ghz 1.5 --sharp || exit
) >results/loaded_sharp.jsonl
python -m checks.loaded_report --collect results/loaded_compare.jsonl results/loaded_revised.jsonl results/loaded_sharp.jsonl
~~~
