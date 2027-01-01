# Does the field vanish behind the nose?

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. Each run in a new process. GHOST used one worker and one BLAS thread. Other cases used four native and BLAS workers. Time covers both GHOST resolutions or one remesh and solve with diagnostics. The prototype also records local element sizes. MiB is process peak resident memory. The cone and ogive controls overlapped a low-priority single-worker Bempp check, including compilation. Rocket tests overlapped low-priority one-worker geometry plans, regression checks, a frozen-sector replay and short prismatic element trials. Compare actual fields separately from cancellation inside the body.

## Test design

Use a 61 mm radius cylinder extending down to −300 mm with a 310 mm straight cone or a 340 mm parabolic ogive. The [piecewise linear meridian](../checks/tip_trial.py) is the same for GHOST and the 96-sided 3-D input. Neither GHOST calculation contains the polygonal approximation in azimuth. Use a 2.4 GHz monostatic polar cut every degree from 0° to 180°. Compare GHOST 16 to GHOST 32, and all 3-D results to GHOST 32. Force 3-D panels on a symmetry sector, without a circular shortcut. A separate [rocket comparison](CURRENT.md) uses 360 azimuths on the equator. Its control is the finer tight run and could share bias.

Plain uses the solver’s original tip handling. A tip that would have been selected on the whole CAD mesh may be on a symmetry cut and escape this rule. The three local variants find isolated cone points with incident angle sum below 300° away from marked creases before cutting. At distance d from such a point, limit edge targets by a h + b d, with h the bulk size. Other cases leave tip handling unchanged. The last column gives the magnetic fraction of the combined equation. Pure electric with separate CHIEF fitting is an additional check. Fine decreases h and increases quadrature order.

| Case | a | b | Magnetic fraction |
|:---|---:|---:|---:|
| plain | – | – | 0.03 |
| restore | 0.14 | 0.21 | 0.03 |
| long | 0.16 | 0.055 | 0.03 |
| wide | 0.22 | 0.033 | 0.03 |
| thin | – | – | 0.01 |
| medium | – | – | 0.12 |
| half | – | – | 0.5 |
| efie | – | – | 0 |
| chief | – | – | 0 |
| fine | – | – | 0.03 |

## Every co-polar sample

Below −40 dB relative to the joint control peak at each frequency report weak samples separately. ΔF is the largest complex change relative to peak. Cross is absolute nominal-null leakage in meters. See [the fields](tip_fields.csv) and [every difference over 1 dB](tip_misses.csv).

| Body, GHz, case | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cone-2.4-ghost | – | 22.41 | 672.5 | 360 | 100.00% | 0 | 0.0482 | 2 | 0 | 0.0843 | 0.001239 | – |
| cone-2.4-plain | 2,952 | 2.07 | 158.7 | 360 | 100.00% | 0 | 0.7801 | 2 | 1 | 10.2824 | 0.02696 | 2.74e-17 |
| cone-2.4-restore | 3,000 | 1.96 | 162.5 | 360 | 100.00% | 0 | 0.9006 | 2 | 0 | 2.5590 | 0.007323 | 2.54e-17 |
| cone-2.4-long | 3,528 | 4.51 | 179.8 | 360 | 100.00% | 0 | 0.6601 | 2 | 0 | 0.7811 | 0.007866 | 2.87e-17 |
| cone-2.4-wide | 4,056 | 2.99 | 195.3 | 360 | 100.00% | 0 | 0.7715 | 2 | 0 | 2.4369 | 0.01132 | 2.07e-17 |
| cone-2.4-thin | 2,952 | 2.41 | 158.9 | 360 | 100.00% | 0 | 0.7511 | 2 | 1 | 9.9654 | 0.02723 | 2.75e-17 |
| cone-2.4-medium | 2,952 | 1.44 | 158.5 | 360 | 100.00% | 0 | 0.9682 | 2 | 1 | 11.8299 | 0.02894 | 2.72e-17 |
| cone-2.4-half | 2,952 | 2.16 | 158.8 | 360 | 81.94% | 1 | 3.1727 | 2 | 1 | 13.7879 | 0.07758 | 2.65e-17 |
| cone-2.4-efie | 2,952 | 2.56 | 126.9 | 360 | 100.00% | 0 | 0.7367 | 2 | 1 | 9.8009 | 0.02745 | 2.75e-17 |
| cone-2.4-chief | 2,952 | 3.45 | 135.0 | 360 | 100.00% | 0 | 0.7073 | 2 | 1 | 10.2948 | 0.0273 | 2.05e-05 |
| cone-2.4-fine | 5,952 | 5.07 | 258.2 | 360 | 100.00% | 0 | 0.9736 | 2 | 1 | 7.1894 | 0.0286 | 1.96e-17 |
| ogive-2.4-ghost | – | 20.53 | 788.6 | 361 | 100.00% | 0 | 0.0758 | 1 | 0 | 0.0803 | 0.0005941 | – |
| ogive-2.4-plain | 2,832 | 2.25 | 159.3 | 361 | 97.78% | 1 | 3.2145 | 1 | 0 | 0.8771 | 0.01719 | 3.97e-17 |
| ogive-2.4-restore | 3,000 | 2.28 | 162.7 | 361 | 100.00% | 0 | 0.7668 | 1 | 0 | 0.7469 | 0.006539 | 3.75e-17 |
| ogive-2.4-long | 4,032 | 2.60 | 197.2 | 361 | 100.00% | 0 | 0.5126 | 1 | 0 | 0.7342 | 0.006046 | 3.14e-17 |
| ogive-2.4-wide | 4,992 | 3.96 | 230.8 | 361 | 100.00% | 0 | 0.4665 | 1 | 0 | 1.1679 | 0.005589 | 3.05e-17 |
| ogive-2.4-thin | 2,832 | 2.57 | 159.1 | 361 | 97.78% | 1 | 3.1283 | 1 | 0 | 1.0779 | 0.0181 | 4e-17 |
| ogive-2.4-medium | 2,832 | 2.02 | 159.4 | 361 | 91.97% | 1 | 3.6826 | 1 | 0 | 0.1285 | 0.01516 | 3.94e-17 |
| ogive-2.4-half | 2,832 | 2.05 | 160.2 | 361 | 78.95% | 3 | 7.0648 | 1 | 0 | 0.7125 | 0.0485 | 3.78e-17 |
| ogive-2.4-efie | 2,832 | 2.40 | 130.5 | 361 | 97.78% | 1 | 3.1281 | 1 | 0 | 1.1665 | 0.01861 | 4.02e-17 |
| ogive-2.4-chief | 2,832 | 4.67 | 133.9 | 361 | 97.78% | 1 | 3.1378 | 1 | 0 | 1.1203 | 0.01892 | 1.52e-05 |
| ogive-2.4-fine | 6,648 | 7.16 | 289.4 | 361 | 99.72% | 0 | 1.0598 | 1 | 0 | 0.4103 | 0.00668 | 3.83e-17 |
| rocket-3-plain | 44,748 | 47.71 | 1780.7 | 656 | 99.39% | 0 | 1.4818 | 64 | 6 | 5.7462 | 0.002814 | 7.98e-16 |
| rocket-3-restore | 44,844 | 47.49 | 1826.8 | 656 | 99.70% | 0 | 1.5000 | 64 | 6 | 5.3156 | 0.0028 | 8.22e-16 |
| rocket-3-long | 46,152 | 50.37 | 1761.3 | 656 | 99.70% | 0 | 1.5122 | 64 | 4 | 5.1219 | 0.002807 | 7.75e-16 |
| rocket-3-wide | 47,424 | 66.40 | 1881.1 | 656 | 99.70% | 0 | 1.5138 | 64 | 6 | 5.1646 | 0.00276 | 8.17e-16 |
| rocket-3-thin | 44,748 | 58.41 | 1806.3 | 656 | 99.39% | 0 | 1.5144 | 64 | 4 | 5.8617 | 0.002576 | 7.99e-16 |
| rocket-3-medium | 44,748 | 54.55 | 1809.6 | 656 | 97.87% | 0 | 1.6242 | 64 | 8 | 6.2516 | 0.005203 | 7.95e-16 |
| rocket-4-plain | 78,852 | 125.60 | 3393.4 | 514 | 100.00% | 0 | 0.8440 | 206 | 0 | 2.8290 | 0.001499 | 9.91e-16 |
| rocket-4-restore | 78,900 | 125.64 | 3483.8 | 514 | 100.00% | 0 | 0.6543 | 206 | 0 | 2.8297 | 0.001588 | 9.68e-16 |
| rocket-4-long | 80,256 | 146.59 | 3546.9 | 514 | 100.00% | 0 | 0.6744 | 206 | 0 | 2.8325 | 0.001434 | 9.64e-16 |
| rocket-4-wide | 81,732 | 140.13 | 3494.0 | 514 | 100.00% | 0 | 0.7021 | 206 | 0 | 2.8375 | 0.001336 | 1e-15 |
| rocket-4-thin | 78,852 | 182.29 | 3432.2 | 514 | 100.00% | 0 | 0.6434 | 206 | 2 | 5.3337 | 0.00119 | 9.92e-16 |
| rocket-4-medium | 78,852 | 154.24 | 3340.6 | 514 | 98.44% | 0 | 1.4811 | 206 | 12 | 8.1929 | 0.003763 | 9.85e-16 |

## Track interior cancellation on the original 20 probes

Keep the physical locations selected by plain, recheck enclosure and clearance after every change, and exclude the separate 20 CHIEF fitting points. Use each location’s peak over sampled directions and polarizations. Plain worst is the zero-based index of the worst original point. Same point gives the peak at that fixed probe. Max and RMS cover the set of check points. All three are relative to unit incident amplitude. Near counts triangles with centers closer than 8 h to an isolated tip. The median longest edge divided by h is restricted to centers within 2 h. Both counts refer to the mesh before fitting.

| Run | Tips | Near | Median / h | Min gap / h | Plain worst | Same point | Max | RMS | Residual |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cone-2.4-plain | 1 | 304 | 0.5254 | 0.788 | 9 | 0.013832 | 0.013832 | 0.0046377 | 7.399e-15 |
| cone-2.4-restore | 1 | 336 | 0.2738 | 0.788 | 9 | 0.015522 | 0.015522 | 0.0050237 | 7.353e-15 |
| cone-2.4-long | 1 | 656 | 0.2696 | 0.803 | 9 | 0.015772 | 0.016796 | 0.0052641 | 9.118e-15 |
| cone-2.4-wide | 1 | 640 | 0.2961 | 0.804 | 9 | 0.011723 | 0.011723 | 0.004008 | 7.663e-15 |
| cone-2.4-thin | 1 | 304 | 0.5254 | 0.788 | 9 | 0.013389 | 0.017767 | 0.0050755 | 8.185e-15 |
| cone-2.4-medium | 1 | 304 | 0.5254 | 0.788 | 9 | 0.012968 | 0.015858 | 0.005727 | 6.456e-15 |
| cone-2.4-half | 1 | 304 | 0.5254 | 0.788 | 9 | 0.025344 | 0.039748 | 0.014745 | 2.151e-15 |
| cone-2.4-efie | 1 | 304 | 0.5254 | 0.788 | 9 | 0.012971 | 0.02009 | 0.0052373 | 2.617e-06 |
| cone-2.4-chief | 1 | 304 | 0.5254 | 0.788 | 9 | 0.0023077 | 0.0043401 | 0.0014104 | 1.691e-05 |
| cone-2.4-fine | 1 | 336 | 0.7022 | 1.117 | 9 | 0.0041443 | 0.0041443 | 0.0014309 | 9.238e-15 |
| ogive-2.4-plain | 1 | 256 | 0.7911 | 0.853 | 15 | 0.017248 | 0.017248 | 0.0053434 | 1.097e-14 |
| ogive-2.4-restore | 1 | 344 | 0.3209 | 0.841 | 15 | 0.017448 | 0.017448 | 0.0055519 | 1.084e-14 |
| ogive-2.4-long | 1 | 920 | 0.2474 | 0.862 | 15 | 0.015966 | 0.015966 | 0.0051374 | 7.967e-15 |
| ogive-2.4-wide | 1 | 1088 | 0.2823 | 0.862 | 15 | 0.011733 | 0.011733 | 0.0039642 | 1.104e-14 |
| ogive-2.4-thin | 1 | 256 | 0.7911 | 0.853 | 15 | 0.029498 | 0.029498 | 0.0081468 | 1.386e-14 |
| ogive-2.4-medium | 1 | 256 | 0.7911 | 0.853 | 15 | 0.011886 | 0.020909 | 0.0064883 | 9.072e-15 |
| ogive-2.4-half | 1 | 256 | 0.7911 | 0.853 | 15 | 0.026701 | 0.033548 | 0.016143 | 1.735e-15 |
| ogive-2.4-efie | 1 | 256 | 0.7911 | 0.853 | 15 | 0.034043 | 0.056267 | 0.014111 | 2.583e-06 |
| ogive-2.4-chief | 1 | 256 | 0.7911 | 0.853 | 15 | 0.0025484 | 0.005017 | 0.0014483 | 7.707e-05 |
| ogive-2.4-fine | 1 | 384 | 0.6097 | 1.201 | 15 | 0.0042039 | 0.0046539 | 0.0014233 | 9.274e-15 |
| rocket-3-plain | 1 | 320 | 0.6410 | 1.895 | 1 | 0.10857 | 0.10857 | 0.010334 | 5.042e-06 |
| rocket-3-restore | 1 | 360 | 0.3989 | 1.898 | 1 | 0.10855 | 0.10855 | 0.010324 | 5.05e-06 |
| rocket-3-long | 1 | 1096 | 0.2559 | 1.896 | 1 | 0.10959 | 0.10959 | 0.01032 | 5.415e-06 |
| rocket-3-wide | 1 | 1256 | 0.2880 | 1.903 | 1 | 0.10735 | 0.10735 | 0.010325 | 4.62e-06 |
| rocket-3-thin | 1 | 320 | 0.6410 | 1.895 | 1 | 0.08238 | 0.08238 | 0.012575 | 6.089e-06 |
| rocket-3-medium | 1 | 320 | 0.6410 | 1.895 | 1 | 0.11949 | 0.11949 | 0.011502 | 4.545e-06 |
| rocket-4-plain | 1 | 304 | 0.8362 | 1.037 | 3 | 0.23878 | 0.23878 | 0.016039 | 6.338e-06 |
| rocket-4-restore | 1 | 352 | 0.3991 | 1.037 | 3 | 0.23859 | 0.23859 | 0.016033 | 6.51e-06 |
| rocket-4-long | 1 | 1080 | 0.2609 | 1.037 | 3 | 0.23942 | 0.23942 | 0.01604 | 6.556e-06 |
| rocket-4-wide | 1 | 1184 | 0.2974 | 1.037 | 3 | 0.2354 | 0.2354 | 0.015938 | 6.062e-06 |
| rocket-4-thin | 1 | 304 | 0.8362 | 1.037 | 3 | 0.21172 | 0.21172 | 0.017973 | 7.726e-06 |
| rocket-4-medium | 1 | 304 | 0.8362 | 1.037 | 3 | 0.19951 | 0.19951 | 0.013832 | 4.758e-06 |

## Alerts and refusals

* cone-2.4-efie — Pure EFIE on a closed conductor can excite spurious interior resonances
* cone-2.4-chief — The unconstrained field is sensitive to interior modes. Check CHIEF sensitivity, refine or compare with the combined field
* ogive-2.4-efie — Pure EFIE on a closed conductor can excite spurious interior resonances
* ogive-2.4-chief — Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket-4-plain — Exterior fields fail to cancel inside the body (maximum 0.239 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-4-restore — Exterior fields fail to cancel inside the body (maximum 0.239 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-4-long — Exterior fields fail to cancel inside the body (maximum 0.239 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-4-wide — Exterior fields fail to cancel inside the body (maximum 0.235 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-4-thin — Exterior fields fail to cancel inside the body (maximum 0.212 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-4-medium — Exterior fields fail to cancel inside the body (maximum 0.2 times the incident field). Check mesh resolution, resonances and material interfaces

## Repeat in tools/FULL_WAVE

Make the plain run first for each mesh family. Retain the tight controls from CURRENT before testing the assembly. Omit `--collect` to use retained fields.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.tip_trial cone ghost --ghz 2.4 || exit
  python -m checks.tip_trial cone plain --ghz 2.4 || exit
  python -m checks.tip_trial cone restore --ghz 2.4 || exit
  python -m checks.tip_trial cone long --ghz 2.4 || exit
  python -m checks.tip_trial cone wide --ghz 2.4 || exit
  python -m checks.tip_trial cone thin --ghz 2.4 || exit
  python -m checks.tip_trial cone medium --ghz 2.4 || exit
  python -m checks.tip_trial cone half --ghz 2.4 || exit
  python -m checks.tip_trial cone efie --ghz 2.4 || exit
  python -m checks.tip_trial cone chief --ghz 2.4 || exit
  python -m checks.tip_trial cone fine --ghz 2.4 || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.tip_trial ogive ghost --ghz 2.4 || exit
  python -m checks.tip_trial ogive plain --ghz 2.4 || exit
  python -m checks.tip_trial ogive restore --ghz 2.4 || exit
  python -m checks.tip_trial ogive long --ghz 2.4 || exit
  python -m checks.tip_trial ogive wide --ghz 2.4 || exit
  python -m checks.tip_trial ogive thin --ghz 2.4 || exit
  python -m checks.tip_trial ogive medium --ghz 2.4 || exit
  python -m checks.tip_trial ogive half --ghz 2.4 || exit
  python -m checks.tip_trial ogive efie --ghz 2.4 || exit
  python -m checks.tip_trial ogive chief --ghz 2.4 || exit
  python -m checks.tip_trial ogive fine --ghz 2.4 || exit
) >results/tip_controls.jsonl
(
  python -m checks.tip_trial rocket plain --ghz 3 || exit
  python -m checks.tip_trial rocket restore --ghz 3 || exit
  python -m checks.tip_trial rocket long --ghz 3 || exit
  python -m checks.tip_trial rocket wide --ghz 3 || exit
  python -m checks.tip_trial rocket thin --ghz 3 || exit
  python -m checks.tip_trial rocket medium --ghz 3 || exit
  python -m checks.tip_trial rocket plain --ghz 4 || exit
  python -m checks.tip_trial rocket restore --ghz 4 || exit
  python -m checks.tip_trial rocket long --ghz 4 || exit
  python -m checks.tip_trial rocket wide --ghz 4 || exit
  python -m checks.tip_trial rocket thin --ghz 4 || exit
  python -m checks.tip_trial rocket medium --ghz 4 || exit
) >results/tip_rocket.jsonl
python -m checks.tip_report --collect results/tip_controls.jsonl results/tip_rocket.jsonl
~~~
