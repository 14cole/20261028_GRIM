# Checking the calibrated warning on different bodies

Apply **angular** as chosen by [the round-body experiment](CALIBRATION.md). Use that rule as is. Inputs for the rules are the two computed fields, their direction labels, the electrical radius from the input bounding box and the ratio of area-weighted RMS longest sides. No reference value enters the flags. Use independent controls where available to count errors on the fine mesh. [All errors above 1 dB and all new flags](warning_changes.csv).

This is an offline replay. No change to the predicted fields or to past solver logs. A quiet return lacks a local warning. It can still be subject to a global warning. Repeated angles and opposite directions count individually. An empty quiet set has maximum zero. Main reaches −40 dB from the control peak at the frequency. Weak includes every lower return.

* [PRIME](PRIME_AUDIT.md) uses the published computation for VV and HH. Keep AA and AB separate. The planes appear in earlier audits and were excluded from calibration. Use the intervals with completed solves only.
* [Rocket](CHECKED.md) checks VV and HH separately against each of two numerical controls. The three grids can share bias.
* [Oblique examples](BLIND.md) were put aside before running. Include all four channels and both transmitter modes.

## PRIME AA

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 6459 | 5770 | 61 | 316 | 172 | 545 | 33 | 6.1706 | 8.6894 |
| angular | main | 6459 | 5770 | 61 | 316 | 172 | 545 | 33 | 6.1706 | 8.6894 |
| point | weak | 39 | 4 | 27 | 30 | 3 | 8 | 6 | 31.1059 | 31.1059 |
| angular | weak | 39 | 4 | 27 | 31 | 3 | 7 | 5 | 31.1059 | 31.1059 |

## PRIME AB

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 2148 | 2099 | 2 | 209 | 182 | 22 | 1 | 4.2781 | 4.3133 |
| angular | main | 2148 | 2099 | 2 | 209 | 182 | 22 | 1 | 4.2781 | 4.3133 |
| point | weak | 18 | 3 | 3 | 8 | 0 | 7 | 0 | 1.8103 | 22.0154 |
| angular | weak | 18 | 3 | 3 | 12 | 1 | 4 | 0 | 1.8103 | 22.0154 |

## Rocket original

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| angular | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| point | weak | 284 | 252 | 4 | 16 | 4 | 20 | 0 | 2.3238 | 8.6445 |
| angular | weak | 284 | 252 | 4 | 22 | 10 | 20 | 0 | 2.3238 | 8.6445 |

## Rocket tight

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| angular | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| point | weak | 274 | 268 | 0 | 16 | 14 | 4 | 0 | 1.1796 | 1.5247 |
| angular | weak | 274 | 268 | 0 | 22 | 20 | 4 | 0 | 1.1796 | 1.5247 |

## Oblique

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| angular | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| point | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |
| angular | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |

## Case by case

Missed / off counts the quiet subset of all errors above 3 dB. Max quiet is in dB. r denotes the size ratio, fine divided by coarse.

| Case | Rule | kR | r | Flags | Missed / off | Max quiet | Weak flags | Weak missed / off | Weak max quiet |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| IVA-AA-5.12 | point | 17.75 | 0.8072 | 28 | 1/2 | 3.1623 | 3 | 0/2 | 0.0000 |
| IVA-AA-5.12 | angular | 17.75 | 0.8072 | 28 | 1/2 | 3.1623 | 3 | 0/2 | 0.0000 |
| IVA-AB-5.12 | point | 17.75 | 0.8184 | 72 | 1/1 | 4.2781 | 3 | 0/1 | 0.0000 |
| IVA-AB-5.12 | angular | 17.75 | 0.8184 | 72 | 1/1 | 4.2781 | 3 | 0/1 | 0.0000 |
| IVC-AA-5.12 | point | 17.58 | 0.8201 | 43 | 0/1 | 1.9818 | 1 | 0/1 | 0.0000 |
| IVC-AA-5.12 | angular | 17.58 | 0.8201 | 43 | 0/1 | 1.9818 | 1 | 0/1 | 0.0000 |
| IVC-AB-5.12 | point | 17.58 | 0.8227 | 120 | 0/1 | 2.2982 | 1 | 0/1 | 0.0000 |
| IVC-AB-5.12 | angular | 17.58 | 0.8227 | 120 | 0/1 | 2.2982 | 1 | 0/1 | 0.0000 |
| IVB-AA-5.12 | point | 17.75 | 0.7753 | 30 | 0/1 | 1.6300 | 13 | 1/9 | 4.6139 |
| IVB-AA-5.12 | angular | 17.75 | 0.7753 | 30 | 0/1 | 1.6300 | 14 | 0/9 | 0.0000 |
| IVB-AB-5.12 | point | 17.75 | 0.7540 | 17 | 0/0 | 0.9020 | 4 | 0/1 | 1.8103 |
| IVB-AB-5.12 | angular | 17.75 | 0.7540 | 17 | 0/0 | 0.9020 | 8 | 0/1 | 1.8103 |
| IVA-AA-7 | point | 24.27 | 0.8208 | 127 | 1/14 | 5.0968 | 3 | 0/3 | 0.0000 |
| IVA-AA-7 | angular | 24.27 | 0.8208 | 127 | 1/14 | 5.0968 | 3 | 0/3 | 0.0000 |
| IVC-AA-7 | point | 24.04 | 0.8452 | 48 | 2/5 | 4.1411 | 2 | 0/2 | 0.0000 |
| IVC-AA-7 | angular | 24.04 | 0.8452 | 48 | 2/5 | 4.1411 | 2 | 0/2 | 0.0000 |
| IVB-AA-7 | point | 24.27 | 0.7430 | 2 | 5/6 | 3.9447 | 0 | 2/2 | 31.1059 |
| IVB-AA-7 | angular | 24.27 | 0.7430 | 2 | 5/6 | 3.9447 | 0 | 2/2 | 31.1059 |
| IVA-AA-10.25 | point | 35.53 | 0.7109 | 23 | 2/5 | 3.8522 | 4 | 2/4 | 8.3401 |
| IVA-AA-10.25 | angular | 35.53 | 0.7109 | 23 | 2/5 | 3.8522 | 4 | 2/4 | 8.3401 |
| IVC-AA-10.24 | point | 35.16 | 0.7338 | 12 | 14/17 | 5.7625 | 3 | 0/2 | 0.8973 |
| IVC-AA-10.24 | angular | 35.16 | 0.7338 | 12 | 14/17 | 5.7625 | 3 | 0/2 | 0.8973 |
| IVB-AA-10.25-paged | point | 35.53 | 0.7675 | 3 | 8/10 | 6.1706 | 1 | 1/2 | 9.5966 |
| IVB-AA-10.25-paged | angular | 35.53 | 0.7675 | 3 | 8/10 | 6.1706 | 1 | 1/2 | 9.5966 |
| original-1.5 | point | 41.74 | 0.7794 | 4 | 0/0 | 0.6218 | 0 | 0/0 | 0.6231 |
| original-1.5 | angular | 41.74 | 0.7794 | 4 | 0/0 | 0.6218 | 0 | 0/0 | 0.6231 |
| tight-1.5 | point | 41.74 | 0.7794 | 4 | 0/0 | 0.5422 | 0 | 0/0 | 0.7966 |
| tight-1.5 | angular | 41.74 | 0.7794 | 4 | 0/0 | 0.5422 | 0 | 0/0 | 0.7966 |
| original-3 | point | 83.48 | 0.7529 | 6 | 0/0 | 0.7791 | 8 | 0/4 | 2.3238 |
| original-3 | angular | 83.48 | 0.7529 | 6 | 0/0 | 0.7791 | 8 | 0/4 | 2.3238 |
| tight-3 | point | 83.48 | 0.7529 | 6 | 0/0 | 0.3602 | 8 | 0/0 | 0.7979 |
| tight-3 | angular | 83.48 | 0.7529 | 6 | 0/0 | 0.3602 | 8 | 0/0 | 0.7979 |
| original-4 | point | 111.3 | 0.7463 | 4 | 0/0 | 0.2840 | 8 | 0/0 | 2.2047 |
| original-4 | angular | 111.3 | 0.7463 | 4 | 0/0 | 0.2840 | 14 | 0/0 | 2.2047 |
| tight-4 | point | 111.3 | 0.7463 | 4 | 0/0 | 0.3275 | 8 | 0/0 | 1.1796 |
| tight-4 | angular | 111.3 | 0.7463 | 4 | 0/0 | 0.3275 | 14 | 0/0 | 1.1796 |
| recess | point | 4.345 | 0.8123 | 0 | 0/0 | 0.0950 | 0 | 0/0 | 0.4826 |
| recess | angular | 4.345 | 0.8123 | 0 | 0/0 | 0.0950 | 0 | 0/0 | 0.4826 |
| flare | point | 3.031 | 0.8306 | 0 | 0/0 | 0.7588 | 0 | 0/0 | 2.1333 |
| flare | angular | 3.031 | 0.8306 | 0 | 0/0 | 0.7588 | 0 | 0/0 | 2.1333 |
| slope | point | 3.311 | 0.8492 | 0 | 0/0 | 0.1398 | 0 | 0/0 | 0.1038 |
| slope | angular | 3.311 | 0.8492 | 0 | 0/0 | 0.1398 | 0 | 0/0 | 0.1038 |
| annulus | point | 2.71 | 0.6881 | 0 | 0/0 | 0.2487 | 0 | 0/0 | 0.0307 |
| annulus | angular | 2.71 | 0.6881 | 0 | 0/0 | 0.2487 | 0 | 0/0 | 0.0307 |
| perfect-mono | point | 6.7 | 0.8023 | 0 | 0/0 | 1.6824 | 0 | 0/0 | 0.8309 |
| perfect-mono | angular | 6.7 | 0.8023 | 0 | 0/0 | 1.6824 | 0 | 0/0 | 0.8309 |
| perfect-bi | point | 6.7 | 0.8023 | 0 | 0/0 | 0.3091 | 0 | 0/0 | 0.0000 |
| perfect-bi | angular | 6.7 | 0.8023 | 0 | 0/0 | 0.3091 | 0 | 0/0 | 0.0000 |
| resins-mono | point | 4.338 | 0.8023 | 0 | 0/0 | 0.1777 | 0 | 0/0 | 0.3603 |
| resins-mono | angular | 4.338 | 0.8023 | 0 | 0/0 | 0.1777 | 0 | 0/0 | 0.3603 |
| resins-bi | point | 4.338 | 0.8023 | 0 | 0/0 | 0.1669 | 0 | 0/0 | 0.0997 |
| resins-bi | angular | 4.338 | 0.8023 | 0 | 0/0 | 0.1669 | 0 | 0/0 | 0.0997 |
| walls-mono | point | 5.065 | 0.8023 | 0 | 0/0 | 0.4705 | 0 | 0/0 | 0.1890 |
| walls-mono | angular | 5.065 | 0.8023 | 0 | 0/0 | 0.4705 | 0 | 0/0 | 0.1890 |
| walls-bi | point | 5.065 | 0.8023 | 0 | 0/0 | 0.4717 | 0 | 0/0 | 0.0000 |
| walls-bi | angular | 5.065 | 0.8023 | 0 | 0/0 | 0.4717 | 0 | 0/0 | 0.0000 |

## Reproduce

Obtain the pinned PRIME data as described in [the original audit](PRIME_AUDIT.md). Use the committed fields and diagnostics for each group. The report verifies the rule selection and reproduces every original pointwise mask.

~~~bash
python -m checks.uncertainty_report angular --paged --rocket --blind
~~~
