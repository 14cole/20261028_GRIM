# Can one mesh comparison warn about a missed null?

Calibration on round bodies with independent meridian solutions. These cases were available during method development. Keep both the Austin aircraft and the long finned body out of this comparison. No rule uses the external control to raise a flag. The rules do not change the fields.

Compare the final VV and HH magnitudes against GHOST. Use the control peak at each frequency for scoring. Main includes the first 40 dB. Weak includes **every** lower sample. For deciding when to warn, the floor is 80 dB below the fine peak over all channels. Use the larger of the two amplitudes at each sample to determine visibility. A quiet sample is one without a local flag. Global alerts can still apply.

* **point** uses the existing magnitude and complex tests. The tolerances are 1 dB through 40 dB down and 3 dB below that. The corresponding complex thresholds are 1 − 10^(−L/20) times the larger amplitude.
* Keep point flags. Each remaining rule also flags a visible sample when a predicted perturbation exceeds (1 − 10^(−3/20)) times the fine amplitude. This change could reduce that return by 3 dB in an adverse direction.
* **quadratic** and **linear** scale the absolute complex change by r^p / (1 − r^p) for p = 2 or 1. Here r is the fine/coarse ratio of area-weighted RMS longest triangle sides. Skip this term on repeat or inverted scales. Actual errors can oscillate, change order and follow a different length scale at a corner.
* **angular** takes the largest absolute change in that channel within 1 / [2 (1 + kR)] radians along either angular cut. R is half the diagonal of the input bounding box. This approximates one radian of change in scattering phase with allowance for the moving polarization basis. No extrapolation across empty parts of the grid.
* **joint** takes the larger of linear and angular. **product** scales angular by the larger of one and the linear multiplier. These are sensitivity tests, without a bound on the field error.

## Selection

Pool both profiles and both bands. Minimize quiet errors over 3 dB, then flags on samples within 1 dB, then quiet errors over 1 dB. Break ties in table order. The chosen rule is **angular**. Repeated angles and symmetric pairs are retained. These counts are descriptive, without a statistical independence assumption.

## Coarse

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 3279 | 3042 | 1 | 376 | 192 | 53 | 0 | 2.4208 | 3.2003 |
| quadratic | main | 3279 | 3042 | 1 | 376 | 192 | 53 | 0 | 2.4208 | 3.2003 |
| linear | main | 3279 | 3042 | 1 | 447 | 253 | 43 | 0 | 2.1847 | 3.2003 |
| angular | main | 3279 | 3042 | 1 | 376 | 192 | 53 | 0 | 2.4208 | 3.2003 |
| joint | main | 3279 | 3042 | 1 | 447 | 253 | 43 | 0 | 2.1847 | 3.2003 |
| product | main | 3279 | 3042 | 1 | 524 | 317 | 30 | 0 | 2.1847 | 3.2003 |
| point | weak | 59 | 11 | 36 | 39 | 3 | 12 | 6 | 8.7469 | 8.7469 |
| quadratic | weak | 59 | 11 | 36 | 47 | 3 | 4 | 0 | 1.4384 | 8.7469 |
| linear | weak | 59 | 11 | 36 | 49 | 3 | 2 | 0 | 1.1507 | 8.7469 |
| angular | weak | 59 | 11 | 36 | 47 | 3 | 4 | 0 | 1.4384 | 8.7469 |
| joint | weak | 59 | 11 | 36 | 49 | 3 | 2 | 0 | 1.1507 | 8.7469 |
| product | weak | 59 | 11 | 36 | 57 | 9 | 0 | 0 | 0.4541 | 8.7469 |

## Standard

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| quadratic | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| linear | main | 3279 | 3278 | 0 | 10 | 9 | 0 | 0 | 0.9637 | 1.2443 |
| angular | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| joint | main | 3279 | 3278 | 0 | 10 | 9 | 0 | 0 | 0.9637 | 1.2443 |
| product | main | 3279 | 3278 | 0 | 11 | 10 | 0 | 0 | 0.9637 | 1.2443 |
| point | weak | 59 | 30 | 1 | 1 | 0 | 28 | 0 | 2.4860 | 7.7306 |
| quadratic | weak | 59 | 30 | 1 | 3 | 2 | 28 | 0 | 2.4860 | 7.7306 |
| linear | weak | 59 | 30 | 1 | 15 | 2 | 16 | 0 | 2.1358 | 7.7306 |
| angular | weak | 59 | 30 | 1 | 1 | 0 | 28 | 0 | 2.4860 | 7.7306 |
| joint | weak | 59 | 30 | 1 | 15 | 2 | 16 | 0 | 2.1358 | 7.7306 |
| product | weak | 59 | 30 | 1 | 16 | 3 | 16 | 0 | 2.1358 | 7.7306 |

## Calibration runs

Linux x64, AMD EPYC 9V74 80-Core Processor, four CPU workers. Seconds include both meshes. MiB is the process high water mark. One process per row. The four-core quota was shared with checks and report generation. [All looks over 1 dB and their flags](calibration_exceptions.csv). [All fields and diagnostics](reliability.jsonl).

| Target | GHz | Profile | r | s | MiB | Within 1 dB (%) | >3 dB | Worst dB | Weak >3 dB | Weak worst dB |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| fin | 1.7 | coarse | 0.7452 | 2.240 | 76.8 | 94.76 | 0 | 2.4060 | 7 | 7.8462 |
| duct | 2.4 | coarse | 0.7160 | 7.034 | 140.4 | 98.97 | 0 | 1.8072 | 0 | 0.0000 |
| washer | 1.8 | coarse | 0.7248 | 2.452 | 89.4 | 100.00 | 0 | 0.5759 | 0 | 0.0000 |
| disk-loaded | 1.7 | coarse | 0.7452 | 2.403 | 81.6 | 100.00 | 0 | 0.6655 | 0 | 0.0000 |
| disk-inductive | 1.45 | coarse | 0.7452 | 3.048 | 81.9 | 86.90 | 0 | 2.6528 | 0 | 0.0000 |
| disk-capacitive | 1.1 | coarse | 0.7369 | 2.878 | 90.0 | 71.60 | 0 | 2.4208 | 27 | 8.7469 |
| washer-inductive | 1.5 | coarse | 0.7156 | 3.880 | 104.0 | 71.03 | 0 | 2.5802 | 0 | 0.0000 |
| cone | 2.4 | coarse | 0.7341 | 3.020 | 126.9 | 97.22 | 0 | 2.6082 | 1 | 4.5901 |
| ogive | 2.4 | coarse | 0.7939 | 5.860 | 137.5 | 95.84 | 1 | 3.2003 | 1 | 3.4007 |
| layer | 1.2 | coarse | 0.7549 | 18.778 | 283.4 | 100.00 | 0 | 0.0841 | 0 | 0.0000 |
| cap | 1.2 | coarse | 0.7465 | 6.757 | 175.9 | 100.00 | 0 | 0.0600 | 0 | 0.0000 |
| thin | 1.4 | coarse | 0.8777 | 9.871 | 166.9 | 100.00 | 0 | 0.2512 | 0 | 0.0000 |
| divided | 1.2 | coarse | 0.8073 | 13.334 | 297.3 | 100.00 | 0 | 0.1566 | 0 | 0.0000 |
| fin | 1.7 | standard | 0.8340 | 10.042 | 212.5 | 100.00 | 0 | 0.6163 | 0 | 2.1358 |
| duct | 2.4 | standard | 0.7325 | 10.266 | 368.3 | 100.00 | 0 | 0.5063 | 0 | 0.0000 |
| washer | 1.8 | standard | 0.8066 | 11.021 | 358.6 | 100.00 | 0 | 0.1019 | 0 | 0.0000 |
| disk-loaded | 1.7 | standard | 0.8348 | 12.652 | 402.8 | 100.00 | 0 | 0.1499 | 0 | 0.0000 |
| disk-inductive | 1.45 | standard | 0.8348 | 12.107 | 405.6 | 100.00 | 0 | 0.8035 | 0 | 0.0000 |
| disk-capacitive | 1.1 | standard | 0.8348 | 11.082 | 405.8 | 100.00 | 0 | 0.5773 | 0 | 2.4860 |
| washer-inductive | 1.5 | standard | 0.7821 | 15.686 | 617.6 | 100.00 | 0 | 0.2678 | 0 | 0.0000 |
| cone | 2.4 | standard | 0.6996 | 11.733 | 310.9 | 100.00 | 0 | 0.9637 | 1 | 7.7306 |
| ogive | 2.4 | standard | 0.7926 | 9.551 | 304.1 | 99.72 | 0 | 1.2443 | 0 | 0.6320 |
| layer | 1.2 | standard | 0.8123 | 29.380 | 504.3 | 100.00 | 0 | 0.0141 | 0 | 0.0000 |
| cap | 1.2 | standard | 0.8340 | 12.308 | 314.1 | 100.00 | 0 | 0.0093 | 0 | 0.0000 |
| thin | 1.4 | standard | 0.7142 | 46.438 | 707.5 | 100.00 | 0 | 0.1205 | 0 | 0.0000 |
| divided | 1.2 | standard | 0.8183 | 26.159 | 569.3 | 100.00 | 0 | 0.0398 | 0 | 0.0000 |

## Reproduce

Use the supplied control fields from [rim trials](COMPETE.md) and the tip trials. For the last four geometries prepare the [meridian controls](MERIDIANS.md) first. Use the usual four-thread limits for FULL_WAVE. The report alone uses the archived fields and requires no GHOST run.

~~~bash
for n in layer cap thin divided; do python -m checks.ghost_compare "$n" --prepare; done
for profile in coarse standard; do
  for n in fin duct washer disk-loaded disk-inductive disk-capacitive washer-inductive cone ogive layer cap thin divided; do
    python -m checks.reliability "$n" "$profile" || exit
  done
done >results/reliability.jsonl
python -m checks.reliability_report
~~~
