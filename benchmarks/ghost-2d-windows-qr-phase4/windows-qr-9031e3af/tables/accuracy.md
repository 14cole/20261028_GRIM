# Every accuracy comparison

[Report](../README.md) · [Methods](../METHOD.md) · [Run table](../results/audit_summary.csv) · [Every channel](../results/accuracy.csv)

The limits are P and E ≤ 1e−12 and F ≤ 1e−10. Miss counts are shown separately. The last count is the union. Each trial has 361 VV and 361 HH columns. Each count comes from the independent all-row audit. Reduced proposals count calls to QR on a smaller row set. Fallbacks include unsuccessful proposals. `s`, `t` and `w` mean standard, tight and weighted. `auto` and `off` use a clean checkout. `idle` disables the patch. `qr` enables support QR. `idleoff` and `qroff` exercise the disabled and enabled patch with compression off. The 361-wide rows are lower-level diagnostics.


## 00 · storage

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [storagememory-s-auto](../results/columns/storagememory-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 0 | 0 |
| [storagesplit-s-auto](../results/columns/storagesplit-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 0 | 0 |
| [storagemapped-s-auto](../results/columns/storagemapped-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 0 | 0 |

## 01 · control

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [main4-s-off](../results/columns/main4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [main4-t-off](../results/columns/main4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [main4-w-off](../results/columns/main4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [main4-s-auto](../results/columns/main4-lu.csv.gz) | 5,832 | 2.4e-13 | 8.29e-12 | HH 74° | 3.75e-11 | HH 170° | 0 / 722 / 0 | 722 | 0 | 0 |
| [main4-t-auto](../results/columns/main4-lu.csv.gz) | 5,832 | 2.69e-14 | 4.42e-12 | HH 74° | 3.42e-11 | HH 170° | 0 / 202 / 0 | 202 | 0 | 0 |
| [main4-w-auto](../results/columns/main4-lu.csv.gz) | 5,832 | 6.18e-13 | 4.62e-12 | HH 74° | 4.46e-11 | VV 241° | 0 / 245 / 0 | 245 | 0 | 0 |
| [main1-s-off](../results/columns/main1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [main1-t-off](../results/columns/main1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [main1-w-off](../results/columns/main1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [main1-s-auto](../results/columns/main1-lu.csv.gz) | 5,832 | 2.4e-13 | 8.29e-12 | HH 74° | 3.75e-11 | HH 170° | 0 / 722 / 0 | 722 | 0 | 0 |
| [main1-t-auto](../results/columns/main1-lu.csv.gz) | 5,832 | 2.69e-14 | 4.42e-12 | HH 74° | 3.42e-11 | HH 170° | 0 / 202 / 0 | 202 | 0 | 0 |
| [main1-w-auto](../results/columns/main1-lu.csv.gz) | 5,832 | 6.18e-13 | 4.62e-12 | HH 74° | 4.46e-11 | VV 241° | 0 / 245 / 0 | 245 | 0 | 0 |

## 02 · mesh

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [mesh120-w-off](../results/columns/mesh120-lu.csv.gz) | 1,504 | 6.74e-14 | 2.45e-13 | HH 325° | 8.93e-13 | HH 347° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh120-w-auto](../results/columns/mesh120-lu.csv.gz) | 1,504 | 6.74e-14 | 5.84e-13 | HH 263° | 8.65e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh120-t-auto](../results/columns/mesh120-lu.csv.gz) | 1,504 | 1.42e-14 | 5.37e-13 | HH 263° | 9.16e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh160-w-off](../results/columns/mesh160-lu.csv.gz) | 1,984 | 8.07e-14 | 3.37e-13 | HH 331° | 1.57e-12 | VV 188° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh160-w-auto](../results/columns/mesh160-lu.csv.gz) | 1,984 | 8.08e-14 | 6.23e-13 | HH 8° | 3.35e-12 | HH 229° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh160-t-auto](../results/columns/mesh160-lu.csv.gz) | 1,984 | 9.71e-15 | 5.24e-13 | HH 27° | 3.19e-12 | HH 229° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh240-w-off](../results/columns/mesh240-lu.csv.gz) | 2,952 | 1.58e-13 | 3.65e-13 | HH 159° | 3.19e-12 | VV 331° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh240-w-auto](../results/columns/mesh240-lu.csv.gz) | 2,952 | 1.58e-13 | 3.46e-12 | HH 6° | 1.07e-11 | HH 204° | 0 / 126 / 0 | 126 | 0 | 0 |
| [mesh240-t-auto](../results/columns/mesh240-lu.csv.gz) | 2,952 | 1.99e-14 | 3.32e-12 | HH 6° | 1.08e-11 | HH 204° | 0 / 101 / 0 | 101 | 0 | 0 |
| [mesh320-w-off](../results/columns/mesh320-lu.csv.gz) | 3,912 | 3.72e-13 | 4.37e-13 | HH 166° | 1.16e-11 | VV 318° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh320-w-auto](../results/columns/mesh320-lu.csv.gz) | 3,912 | 3.71e-13 | 3.06e-12 | HH 51° | 1.32e-11 | HH 124° | 0 / 189 / 0 | 189 | 0 | 0 |
| [mesh320-t-auto](../results/columns/mesh320-lu.csv.gz) | 3,912 | 1.63e-14 | 2.91e-12 | HH 51° | 1.46e-11 | HH 124° | 0 / 163 / 0 | 163 | 0 | 0 |
| [mesh400-w-off](../results/columns/mesh400-lu.csv.gz) | 4,872 | 1.75e-13 | 4.67e-13 | HH 190° | 1.02e-11 | VV 97° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh400-w-auto](../results/columns/mesh400-lu.csv.gz) | 4,872 | 1.75e-13 | 2.12e-12 | HH 51° | 1.02e-11 | VV 96° | 0 / 140 / 0 | 140 | 0 | 0 |
| [mesh400-t-auto](../results/columns/mesh400-lu.csv.gz) | 4,872 | 1.26e-14 | 1.96e-12 | HH 51° | 8.3e-12 | HH 130° | 0 / 103 / 0 | 103 | 0 | 0 |
| [mesh440-w-off](../results/columns/mesh440-lu.csv.gz) | 5,352 | 2.23e-13 | 4.56e-13 | HH 344° | 2.74e-12 | VV 225° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh440-w-auto](../results/columns/mesh440-lu.csv.gz) | 5,352 | 2.23e-13 | 5.5e-12 | HH 74° | 3.2e-11 | HH 148° | 0 / 237 / 0 | 237 | 0 | 0 |
| [mesh440-t-auto](../results/columns/mesh440-lu.csv.gz) | 5,352 | 3.24e-14 | 5.35e-12 | HH 74° | 3.35e-11 | HH 148° | 0 / 213 / 0 | 213 | 0 | 0 |
| [mesh520-w-off](../results/columns/mesh520-lu.csv.gz) | 6,312 | 2.65e-13 | 6.21e-13 | HH 158° | 2.17e-11 | VV 191° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh520-w-auto](../results/columns/mesh520-lu.csv.gz) | 6,312 | 2.65e-13 | 2.88e-12 | HH 106° | 2.17e-11 | VV 191° | 0 / 208 / 0 | 208 | 0 | 0 |
| [mesh520-t-auto](../results/columns/mesh520-lu.csv.gz) | 6,312 | 3.19e-14 | 2.62e-12 | HH 106° | 1.62e-11 | HH 148° | 0 / 171 / 0 | 171 | 0 | 0 |
| [mesh600-w-off](../results/columns/mesh600-lu.csv.gz) | 7,272 | 4.89e-13 | 8.64e-13 | HH 304° | 2.15e-11 | VV 252° | 0 / 0 / 0 | 0 | 0 | 0 |
| [mesh600-w-auto](../results/columns/mesh600-lu.csv.gz) | 7,272 | 4.89e-13 | 4.41e-12 | HH 74° | 2.62e-11 | HH 169° | 0 / 313 / 0 | 313 | 0 | 0 |
| [mesh600-t-auto](../results/columns/mesh600-lu.csv.gz) | 7,272 | 9.21e-14 | 3.97e-12 | HH 74° | 2.79e-11 | HH 169° | 0 / 222 / 0 | 222 | 0 | 0 |

## 03 · foil-control

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [unpatched9-s-auto](../results/columns/unpatched9-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 0° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 0 | 1 |
| [unpatched9-s-off](../results/columns/unpatched9-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 0° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 0 | 0 |
| [unpatched8-s-auto](../results/columns/unpatched8-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 360° | 2.49e-12 | VV 309° | 0 / 0 / 0 | 0 | 0 | 1 |
| [unpatched8-s-off](../results/columns/unpatched8-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 360° | 2.49e-12 | VV 309° | 0 / 0 / 0 | 0 | 0 | 0 |
| [unpatched10-s-auto](../results/columns/unpatched10-lu.csv.gz) | 28,402 | 2.47e-13 | 1.01e-13 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 0 | 1 |
| [unpatched10-s-off](../results/columns/unpatched10-lu.csv.gz) | 28,402 | 2.47e-13 | 9.97e-14 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 0 | 0 |

## 04 · switch

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [switch4-s-idleoff](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch4-t-idleoff](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch4-w-idleoff](../results/columns/switch4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch4-s-qroff](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch4-t-qroff](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch4-w-qroff](../results/columns/switch4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch4-s-idle](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.4e-13 | 8.29e-12 | HH 74° | 3.75e-11 | HH 170° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch4-t-idle](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.69e-14 | 4.42e-12 | HH 74° | 3.42e-11 | HH 170° | 0 / 202 / 0 | 202 | 0 | 0 |
| [switch4-w-idle](../results/columns/switch4-lu.csv.gz) | 5,832 | 6.18e-13 | 4.62e-12 | HH 74° | 4.46e-11 | VV 241° | 0 / 245 / 0 | 245 | 0 | 0 |
| [switch4-s-qr](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 4 | 0 |
| [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [switch1-s-idleoff](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch1-t-idleoff](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch1-w-idleoff](../results/columns/switch1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch1-s-qroff](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch1-t-qroff](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch1-w-qroff](../results/columns/switch1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [switch1-s-idle](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.4e-13 | 8.29e-12 | HH 74° | 3.75e-11 | HH 170° | 0 / 722 / 0 | 722 | 0 | 0 |
| [switch1-t-idle](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.69e-14 | 4.42e-12 | HH 74° | 3.42e-11 | HH 170° | 0 / 202 / 0 | 202 | 0 | 0 |
| [switch1-w-idle](../results/columns/switch1-lu.csv.gz) | 5,832 | 6.18e-13 | 4.62e-12 | HH 74° | 4.46e-11 | VV 241° | 0 / 245 / 0 | 245 | 0 | 0 |
| [switch1-s-qr](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [switch1-t-qr](../results/columns/switch1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 4 | 0 |
| [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |

## 05 · coats

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coat4-s-off](../results/columns/coat4-lu.csv.gz) | 1,504 | 5.42e-14 | 1.19e-12 | HH 141° | 2.24e-12 | HH 161° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coat4-t-off](../results/columns/coat4-lu.csv.gz) | 1,504 | 1.42e-14 | 1.64e-13 | HH 219° | 4.57e-13 | HH 337° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat4-w-off](../results/columns/coat4-lu.csv.gz) | 1,504 | 6.74e-14 | 2.45e-13 | HH 325° | 8.93e-13 | HH 347° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat4-s-auto](../results/columns/coat4-lu.csv.gz) | 1,504 | 5.42e-14 | 1.44e-12 | HH 263° | 7.43e-12 | HH 263° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coat4-t-auto](../results/columns/coat4-lu.csv.gz) | 1,504 | 1.42e-14 | 5.37e-13 | HH 263° | 9.16e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat4-w-auto](../results/columns/coat4-lu.csv.gz) | 1,504 | 6.74e-14 | 5.84e-13 | HH 263° | 8.65e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat4-s-qr](../results/columns/coat4-lu.csv.gz) | 1,504 | 5.42e-14 | 1.19e-12 | HH 141° | 2.24e-12 | HH 161° | 0 / 361 / 0 | 361 | 2 | 0 |
| [coat4-t-qr](../results/columns/coat4-lu.csv.gz) | 1,504 | 1.42e-14 | 1.64e-13 | HH 219° | 4.59e-13 | HH 337° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coat4-w-qr](../results/columns/coat4-lu.csv.gz) | 1,504 | 6.74e-14 | 2.45e-13 | HH 325° | 8.91e-13 | HH 347° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coat4-w-idle](../results/columns/coat4-lu.csv.gz) | 1,504 | 6.74e-14 | 5.84e-13 | HH 263° | 8.65e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat1-s-off](../results/columns/coat1-lu.csv.gz) | 1,504 | 5.42e-14 | 1.19e-12 | HH 141° | 2.23e-12 | HH 161° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coat1-t-off](../results/columns/coat1-lu.csv.gz) | 1,504 | 1.42e-14 | 1.64e-13 | HH 219° | 4.56e-13 | HH 337° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat1-w-off](../results/columns/coat1-lu.csv.gz) | 1,504 | 6.74e-14 | 2.45e-13 | HH 325° | 8.91e-13 | HH 347° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat1-s-auto](../results/columns/coat1-lu.csv.gz) | 1,504 | 5.42e-14 | 1.44e-12 | HH 263° | 7.43e-12 | HH 263° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coat1-t-auto](../results/columns/coat1-lu.csv.gz) | 1,504 | 1.42e-14 | 5.37e-13 | HH 263° | 9.16e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat1-w-auto](../results/columns/coat1-lu.csv.gz) | 1,504 | 6.74e-14 | 5.84e-13 | HH 263° | 8.65e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coat1-s-qr](../results/columns/coat1-lu.csv.gz) | 1,504 | 5.42e-14 | 1.19e-12 | HH 141° | 2.23e-12 | HH 161° | 0 / 361 / 0 | 361 | 2 | 0 |
| [coat1-t-qr](../results/columns/coat1-lu.csv.gz) | 1,504 | 1.42e-14 | 1.64e-13 | HH 219° | 4.59e-13 | HH 335° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coat1-w-qr](../results/columns/coat1-lu.csv.gz) | 1,504 | 6.74e-14 | 2.45e-13 | HH 325° | 8.89e-13 | HH 347° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coat1-w-idle](../results/columns/coat1-lu.csv.gz) | 1,504 | 6.74e-14 | 5.84e-13 | HH 263° | 8.65e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh4-s-off](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 247 | 512 | 0 | 0 |
| [coatHigh4-t-off](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 3.71e-15 | 2.47e-13 | HH 163° | 5.82e-12 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh4-w-off](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 2.03e-14 | 3.58e-13 | HH 116° | 1.59e-11 | HH 86° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh4-s-auto](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 221 | 512 | 0 | 0 |
| [coatHigh4-t-auto](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 3.71e-15 | 2.7e-13 | HH 337° | 3.54e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh4-w-auto](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 2.03e-14 | 3.89e-13 | HH 277° | 3.98e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh4-s-qr](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 247 | 512 | 2 | 0 |
| [coatHigh4-t-qr](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 3.71e-15 | 2.47e-13 | HH 163° | 5.82e-12 | VV 185° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHigh4-w-qr](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 2.03e-14 | 3.58e-13 | HH 116° | 1.59e-11 | HH 86° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHigh4-w-idle](../results/columns/coatHigh4-lu.csv.gz) | 1,512 | 2.03e-14 | 3.89e-13 | HH 277° | 3.98e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh1-s-off](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 247 | 512 | 0 | 0 |
| [coatHigh1-t-off](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 3.71e-15 | 2.47e-13 | HH 163° | 5.8e-12 | VV 183° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh1-w-off](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 2.03e-14 | 3.58e-13 | HH 116° | 1.6e-11 | HH 86° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh1-s-auto](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 221 | 512 | 0 | 0 |
| [coatHigh1-t-auto](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 3.71e-15 | 2.7e-13 | HH 337° | 3.55e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh1-w-auto](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 2.03e-14 | 3.89e-13 | HH 277° | 3.98e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHigh1-s-qr](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 6.41e-14 | 2.94e-12 | HH 91° | 1.95e-10 | VV 272° | 0 / 361 / 247 | 512 | 2 | 0 |
| [coatHigh1-t-qr](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 3.71e-15 | 2.47e-13 | HH 163° | 5.8e-12 | VV 183° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHigh1-w-qr](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 2.03e-14 | 3.58e-13 | HH 116° | 1.6e-11 | HH 86° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHigh1-w-idle](../results/columns/coatHigh1-lu.csv.gz) | 1,512 | 2.03e-14 | 3.89e-13 | HH 277° | 3.98e-11 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew4-s-off](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 8.96e-14 | 1.22e-12 | HH 236° | 3.14e-12 | HH 262° | 0 / 263 / 0 | 263 | 0 | 0 |
| [coatSkew4-t-off](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 9.18e-15 | 8.29e-14 | HH 201° | 1.69e-13 | HH 277° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew4-w-off](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 7.09e-14 | 1.87e-13 | HH 176° | 5.18e-13 | VV 151° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew4-s-auto](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 8.96e-14 | 1.35e-12 | HH 298° | 4.73e-12 | HH 297° | 0 / 263 / 0 | 263 | 0 | 0 |
| [coatSkew4-t-auto](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 9.18e-15 | 3.07e-13 | HH 298° | 2.77e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew4-w-auto](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 7.09e-14 | 4.01e-13 | HH 298° | 2.73e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew4-s-qr](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 8.96e-14 | 1.22e-12 | HH 236° | 3.14e-12 | HH 262° | 0 / 263 / 0 | 263 | 2 | 0 |
| [coatSkew4-t-qr](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 9.18e-15 | 8.29e-14 | HH 201° | 1.69e-13 | HH 279° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkew4-w-qr](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 7.09e-14 | 1.87e-13 | HH 176° | 5.18e-13 | VV 151° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkew4-w-idle](../results/columns/coatSkew4-lu.csv.gz) | 1,500 | 7.09e-14 | 4.01e-13 | HH 298° | 2.73e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew1-s-off](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 8.96e-14 | 1.22e-12 | HH 236° | 3.14e-12 | HH 262° | 0 / 263 / 0 | 263 | 0 | 0 |
| [coatSkew1-t-off](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 9.16e-15 | 8.29e-14 | HH 201° | 1.69e-13 | HH 277° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew1-w-off](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 7.09e-14 | 1.87e-13 | HH 176° | 5.07e-13 | VV 154° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew1-s-auto](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 8.96e-14 | 1.35e-12 | HH 298° | 4.73e-12 | HH 297° | 0 / 263 / 0 | 263 | 0 | 0 |
| [coatSkew1-t-auto](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 9.16e-15 | 3.07e-13 | HH 298° | 2.77e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew1-w-auto](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 7.09e-14 | 4.01e-13 | HH 298° | 2.73e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkew1-s-qr](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 8.96e-14 | 1.22e-12 | HH 236° | 3.14e-12 | HH 262° | 0 / 263 / 0 | 263 | 2 | 0 |
| [coatSkew1-t-qr](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 9.16e-15 | 8.29e-14 | HH 201° | 1.68e-13 | HH 277° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkew1-w-qr](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 7.09e-14 | 1.87e-13 | HH 176° | 5.07e-13 | VV 154° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkew1-w-idle](../results/columns/coatSkew1-lu.csv.gz) | 1,500 | 7.09e-14 | 4.01e-13 | HH 298° | 2.73e-12 | HH 298° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag4-s-off](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 7.55e-14 | 1.15e-12 | HH 233° | 2.28e-12 | HH 128° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatMag4-t-off](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 1.23e-14 | 1.34e-13 | HH 109° | 5.14e-13 | HH 174° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag4-w-off](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 6.56e-14 | 2.36e-13 | HH 252° | 1.01e-12 | VV 123° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag4-s-auto](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 7.55e-14 | 1.42e-12 | HH 263° | 1.01e-11 | HH 263° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatMag4-t-auto](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 1.23e-14 | 4.86e-13 | HH 263° | 8.8e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag4-w-auto](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 6.56e-14 | 5.63e-13 | HH 263° | 8.35e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag4-s-qr](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 7.55e-14 | 1.15e-12 | HH 233° | 2.28e-12 | HH 128° | 0 / 361 / 0 | 361 | 2 | 0 |
| [coatMag4-t-qr](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 1.24e-14 | 1.34e-13 | HH 109° | 5.14e-13 | HH 174° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatMag4-w-qr](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 6.56e-14 | 2.36e-13 | HH 252° | 1.01e-12 | VV 123° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatMag4-w-idle](../results/columns/coatMag4-lu.csv.gz) | 1,504 | 6.56e-14 | 5.63e-13 | HH 263° | 8.35e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag1-s-off](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 7.54e-14 | 1.15e-12 | HH 233° | 2.27e-12 | HH 128° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatMag1-t-off](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 1.24e-14 | 1.34e-13 | HH 109° | 5.08e-13 | HH 178° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag1-w-off](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 6.56e-14 | 2.36e-13 | HH 252° | 1.04e-12 | VV 125° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag1-s-auto](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 7.54e-14 | 1.42e-12 | HH 263° | 1.01e-11 | HH 263° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatMag1-t-auto](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 1.24e-14 | 4.86e-13 | HH 263° | 8.79e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag1-w-auto](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 6.56e-14 | 5.63e-13 | HH 263° | 8.34e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMag1-s-qr](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 7.54e-14 | 1.15e-12 | HH 233° | 2.27e-12 | HH 128° | 0 / 361 / 0 | 361 | 2 | 0 |
| [coatMag1-t-qr](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 1.24e-14 | 1.34e-13 | HH 109° | 5.08e-13 | HH 178° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatMag1-w-qr](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 6.56e-14 | 2.36e-13 | HH 252° | 1.04e-12 | VV 125° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatMag1-w-idle](../results/columns/coatMag1-lu.csv.gz) | 1,504 | 6.56e-14 | 5.63e-13 | HH 263° | 8.34e-12 | HH 263° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-s-off](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.7e-13 | VV 130° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-t-off](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.56e-13 | VV 194° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-w-off](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.62e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-s-auto](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.7e-13 | VV 130° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-t-auto](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.56e-13 | VV 194° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-w-auto](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.62e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC4-s-qr](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.7e-13 | VV 130° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC4-t-qr](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.56e-13 | VV 194° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC4-w-qr](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.62e-13 | VV 185° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC4-w-idle](../results/columns/coatIBC4-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.62e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-s-off](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.62e-13 | VV 129° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-t-off](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.5e-13 | VV 194° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-w-off](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.67e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-s-auto](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.62e-13 | VV 129° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-t-auto](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.5e-13 | VV 194° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-w-auto](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.67e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatIBC1-s-qr](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 7.4e-14 | 3.54e-13 | HH 205° | 6.62e-13 | VV 129° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC1-t-qr](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 1.23e-14 | 4.84e-14 | VV 323° | 2.5e-13 | VV 194° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC1-w-qr](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.67e-13 | VV 185° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatIBC1-w-idle](../results/columns/coatIBC1-lu.csv.gz) | 1,504 | 8.21e-14 | 1.13e-13 | HH 253° | 3.67e-13 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |

## 06 · width

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [w128t4-s-auto](../results/columns/w128t4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.58e-12 | HH 108° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w128t4-t-auto](../results/columns/w128t4-lu.csv.gz) | 5,832 | 2.69e-14 | 7.57e-13 | HH 108° | 3.66e-12 | HH 108° | 0 / 0 / 0 | 0 | 0 | 0 |
| [w128t4-w-auto](../results/columns/w128t4-lu.csv.gz) | 5,832 | 6.18e-13 | 9.54e-13 | HH 108° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [w128t4-s-qr](../results/columns/w128t4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 6 | 0 |
| [w128t4-t-qr](../results/columns/w128t4-lu.csv.gz) | 5,832 | 2.7e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 6 | 0 |
| [w128t4-w-qr](../results/columns/w128t4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 6 | 0 |
| [w128t1-s-auto](../results/columns/w128t1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.58e-12 | HH 108° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w128t1-t-auto](../results/columns/w128t1-lu.csv.gz) | 5,832 | 2.69e-14 | 7.57e-13 | HH 108° | 3.66e-12 | HH 108° | 0 / 0 / 0 | 0 | 0 | 0 |
| [w128t1-w-auto](../results/columns/w128t1-lu.csv.gz) | 5,832 | 6.18e-13 | 9.54e-13 | HH 108° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 0 | 0 |
| [w128t1-s-qr](../results/columns/w128t1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 6 | 0 |
| [w128t1-t-qr](../results/columns/w128t1-lu.csv.gz) | 5,832 | 2.7e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 6 | 0 |
| [w128t1-w-qr](../results/columns/w128t1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 6 | 0 |
| [w192t4-s-auto](../results/columns/w192t4-lu.csv.gz) | 5,832 | 2.4e-13 | 7.78e-12 | HH 108° | 3.97e-11 | HH 148° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w192t4-t-auto](../results/columns/w192t4-lu.csv.gz) | 5,832 | 2.69e-14 | 3.96e-12 | HH 107° | 3.63e-11 | HH 148° | 0 / 175 / 0 | 175 | 0 | 0 |
| [w192t4-w-auto](../results/columns/w192t4-lu.csv.gz) | 5,832 | 6.18e-13 | 4.16e-12 | HH 107° | 4.46e-11 | VV 241° | 0 / 192 / 0 | 192 | 0 | 0 |
| [w192t4-s-qr](../results/columns/w192t4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [w192t4-t-qr](../results/columns/w192t4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 174° | 0 / 0 / 0 | 0 | 4 | 0 |
| [w192t4-w-qr](../results/columns/w192t4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [w192t1-s-auto](../results/columns/w192t1-lu.csv.gz) | 5,832 | 2.4e-13 | 7.78e-12 | HH 108° | 3.97e-11 | HH 148° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w192t1-t-auto](../results/columns/w192t1-lu.csv.gz) | 5,832 | 2.69e-14 | 3.96e-12 | HH 107° | 3.63e-11 | HH 148° | 0 / 175 / 0 | 175 | 0 | 0 |
| [w192t1-w-auto](../results/columns/w192t1-lu.csv.gz) | 5,832 | 6.18e-13 | 4.16e-12 | HH 107° | 4.46e-11 | VV 241° | 0 / 192 / 0 | 192 | 0 | 0 |
| [w192t1-s-qr](../results/columns/w192t1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [w192t1-t-qr](../results/columns/w192t1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 174° | 0 / 0 / 0 | 0 | 4 | 0 |
| [w192t1-w-qr](../results/columns/w192t1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [w361t4-s-auto](../results/columns/w361t4-lu.csv.gz) | 5,832 | 2.4e-13 | 7.61e-12 | HH 74° | 3.4e-11 | HH 135° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w361t4-t-auto](../results/columns/w361t4-lu.csv.gz) | 5,832 | 2.69e-14 | 3.73e-12 | HH 75° | 3.13e-11 | HH 135° | 0 / 210 / 0 | 210 | 0 | 0 |
| [w361t4-w-auto](../results/columns/w361t4-lu.csv.gz) | 5,832 | 6.18e-13 | 3.93e-12 | HH 75° | 4.46e-11 | VV 241° | 0 / 302 / 0 | 302 | 0 | 0 |
| [w361t4-s-qr](../results/columns/w361t4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 2 | 0 |
| [w361t4-t-qr](../results/columns/w361t4-lu.csv.gz) | 5,832 | 2.7e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 2 | 0 |
| [w361t4-w-qr](../results/columns/w361t4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 2 | 0 |
| [w361t1-s-auto](../results/columns/w361t1-lu.csv.gz) | 5,832 | 2.4e-13 | 7.61e-12 | HH 74° | 3.4e-11 | HH 135° | 0 / 722 / 0 | 722 | 0 | 0 |
| [w361t1-t-auto](../results/columns/w361t1-lu.csv.gz) | 5,832 | 2.69e-14 | 3.73e-12 | HH 75° | 3.13e-11 | HH 135° | 0 / 210 / 0 | 210 | 0 | 0 |
| [w361t1-w-auto](../results/columns/w361t1-lu.csv.gz) | 5,832 | 6.18e-13 | 3.93e-12 | HH 75° | 4.46e-11 | VV 241° | 0 / 302 / 0 | 302 | 0 | 0 |
| [w361t1-s-qr](../results/columns/w361t1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 2 | 0 |
| [w361t1-t-qr](../results/columns/w361t1-lu.csv.gz) | 5,832 | 2.7e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 174° | 0 / 0 / 0 | 0 | 2 | 0 |
| [w361t1-w-qr](../results/columns/w361t1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 2 | 0 |

## 07 · orders

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [orderreverset4-s-auto](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 2.4e-13 | 8.3e-12 | HH 286° | 8.36e-11 | HH 256° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderreverset4-t-auto](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 2.69e-14 | 4.49e-12 | HH 286° | 8.24e-11 | HH 256° | 0 / 194 / 0 | 194 | 0 | 0 |
| [orderreverset4-w-auto](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 6.18e-13 | 4.68e-12 | HH 286° | 8.66e-11 | HH 255° | 0 / 219 / 0 | 219 | 0 | 0 |
| [orderreverset4-s-qr](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderreverset4-t-qr](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderreverset4-w-qr](../results/columns/orderreverset4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderreverset1-s-auto](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 2.4e-13 | 8.3e-12 | HH 286° | 8.36e-11 | HH 256° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderreverset1-t-auto](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 2.69e-14 | 4.49e-12 | HH 286° | 8.24e-11 | HH 256° | 0 / 194 / 0 | 194 | 0 | 0 |
| [orderreverset1-w-auto](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 6.18e-13 | 4.68e-12 | HH 286° | 8.66e-11 | HH 255° | 0 / 219 / 0 | 219 | 0 | 0 |
| [orderreverset1-s-qr](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderreverset1-t-qr](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 174° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderreverset1-w-qr](../results/columns/orderreverset1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderstridet4-s-auto](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.64e-12 | HH 53° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderstridet4-t-auto](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 2.69e-14 | 8.51e-13 | HH 357° | 6.11e-12 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [orderstridet4-w-auto](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 6.18e-13 | 1.05e-12 | HH 357° | 4.46e-11 | VV 241° | 0 / 7 / 0 | 7 | 0 | 0 |
| [orderstridet4-s-qr](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 2 | 0 |
| [orderstridet4-t-qr](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 2 | 0 |
| [orderstridet4-w-qr](../results/columns/orderstridet4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 2 | 0 |
| [orderstridet1-s-auto](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.64e-12 | HH 53° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderstridet1-t-auto](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 2.69e-14 | 8.51e-13 | HH 357° | 6.11e-12 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [orderstridet1-w-auto](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 6.18e-13 | 1.05e-12 | HH 357° | 4.46e-11 | VV 241° | 0 / 7 / 0 | 7 | 0 | 0 |
| [orderstridet1-s-qr](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 2 | 0 |
| [orderstridet1-t-qr](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 173° | 0 / 0 / 0 | 0 | 2 | 0 |
| [orderstridet1-w-qr](../results/columns/orderstridet1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 2 | 0 |
| [orderrotatet4-s-auto](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 2.4e-13 | 8.3e-12 | HH 286° | 8.36e-11 | HH 256° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderrotatet4-t-auto](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 2.69e-14 | 4.49e-12 | HH 286° | 8.24e-11 | HH 256° | 0 / 194 / 0 | 194 | 0 | 0 |
| [orderrotatet4-w-auto](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 6.18e-13 | 4.68e-12 | HH 286° | 8.66e-11 | HH 255° | 0 / 219 / 0 | 219 | 0 | 0 |
| [orderrotatet4-s-qr](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderrotatet4-t-qr](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 176° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderrotatet4-w-qr](../results/columns/orderrotatet4-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderrotatet1-s-auto](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 2.4e-13 | 8.3e-12 | HH 286° | 8.36e-11 | HH 256° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderrotatet1-t-auto](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 2.69e-14 | 4.49e-12 | HH 286° | 8.24e-11 | HH 256° | 0 / 194 / 0 | 194 | 0 | 0 |
| [orderrotatet1-w-auto](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 6.18e-13 | 4.68e-12 | HH 286° | 8.66e-11 | HH 255° | 0 / 219 / 0 | 219 | 0 | 0 |
| [orderrotatet1-s-qr](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 234° | 1.8e-11 | VV 272° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderrotatet1-t-qr](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225° | 2.01e-12 | VV 174° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderrotatet1-w-qr](../results/columns/orderrotatet1-lu.csv.gz) | 5,832 | 6.18e-13 | 5.39e-13 | HH 205° | 4.46e-11 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderoffsett4-s-auto](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 2.4e-13 | 5.19e-12 | HH 269.375° | 1.8e-11 | VV 272.375° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderoffsett4-t-auto](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 2.69e-14 | 1.38e-12 | HH 269.375° | 1.26e-11 | HH 269.375° | 0 / 12 / 0 | 12 | 0 | 0 |
| [orderoffsett4-w-auto](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 6.17e-13 | 1.59e-12 | HH 269.375° | 4.46e-11 | VV 240.375° | 0 / 30 / 0 | 30 | 0 | 0 |
| [orderoffsett4-s-qr](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 233.375° | 1.8e-11 | VV 272.375° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderoffsett4-t-qr](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225.375° | 2.01e-12 | VV 175.375° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderoffsett4-w-qr](../results/columns/orderoffsett4-lu.csv.gz) | 5,832 | 6.17e-13 | 5.39e-13 | HH 205.375° | 4.46e-11 | VV 240.375° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderoffsett1-s-auto](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 2.4e-13 | 5.19e-12 | HH 269.375° | 1.8e-11 | VV 272.375° | 0 / 722 / 0 | 722 | 0 | 0 |
| [orderoffsett1-t-auto](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 2.69e-14 | 1.38e-12 | HH 269.375° | 1.26e-11 | HH 269.375° | 0 / 12 / 0 | 12 | 0 | 0 |
| [orderoffsett1-w-auto](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 6.17e-13 | 1.59e-12 | HH 269.375° | 4.46e-11 | VV 240.375° | 0 / 30 / 0 | 30 | 0 | 0 |
| [orderoffsett1-s-qr](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 2.4e-13 | 4.25e-12 | HH 233.375° | 1.8e-11 | VV 272.375° | 0 / 722 / 0 | 722 | 4 | 0 |
| [orderoffsett1-t-qr](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 2.69e-14 | 2.7e-13 | HH 225.375° | 2.01e-12 | VV 175.375° | 0 / 0 / 0 | 0 | 4 | 0 |
| [orderoffsett1-w-qr](../results/columns/orderoffsett1-lu.csv.gz) | 5,832 | 6.17e-13 | 5.39e-13 | HH 205.375° | 4.46e-11 | VV 240.375° | 0 / 0 / 0 | 0 | 4 | 0 |

## 08 · materials

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coatOffsett4-s-off](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.72e-13 | 1.73e-12 | HH 284° | 7.23e-12 | VV 318° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatOffsett4-t-off](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 2e-14 | 1.4e-13 | HH 264° | 2.03e-13 | VV 195° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatOffsett4-w-off](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.5e-13 | 2.88e-13 | HH 347° | 2.31e-12 | VV 252° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatOffsett4-s-auto](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.72e-13 | 2.57e-12 | HH 316° | 1.35e-11 | HH 316° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatOffsett4-t-auto](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 2e-14 | 1.1e-12 | HH 346° | 1.09e-11 | HH 316° | 0 / 10 / 0 | 10 | 0 | 0 |
| [coatOffsett4-w-auto](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.5e-13 | 1.26e-12 | HH 346° | 1.11e-11 | HH 316° | 0 / 16 / 0 | 16 | 0 | 0 |
| [coatOffsett4-s-qr](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.72e-13 | 1.73e-12 | HH 284° | 7.23e-12 | VV 318° | 0 / 361 / 0 | 361 | 4 | 0 |
| [coatOffsett4-w-qr](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 1.5e-13 | 2.88e-13 | HH 347° | 2.31e-12 | VV 252° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatOffsett4-t-qr](../results/columns/coatOffsett4-lu.csv.gz) | 2,488 | 2e-14 | 1.4e-13 | HH 262° | 2.03e-13 | VV 195° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHight4-s-off](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 8.71e-14 | 7.37e-12 | HH 63° | 2.79e-10 | HH 352° | 0 / 722 / 485 | 722 | 0 | 0 |
| [coatSkewHight4-t-off](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 1.27e-14 | 5.58e-13 | HH 273° | 3.25e-11 | VV 213° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHight4-w-off](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 3.08e-14 | 6.48e-13 | HH 237° | 3.28e-11 | VV 189° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHight4-s-auto](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 8.72e-14 | 7.37e-12 | HH 63° | 2.79e-10 | HH 352° | 0 / 722 / 484 | 722 | 0 | 0 |
| [coatSkewHight4-t-auto](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 1.27e-14 | 5.6e-13 | HH 269° | 3.25e-11 | VV 213° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHight4-w-auto](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 3.08e-14 | 6.55e-13 | HH 237° | 3.28e-11 | VV 189° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHight4-s-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 8.71e-14 | 7.37e-12 | HH 63° | 2.79e-10 | HH 352° | 0 / 722 / 485 | 722 | 4 | 0 |
| [coatSkewHight4-w-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 3.08e-14 | 6.48e-13 | HH 237° | 3.28e-11 | VV 189° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHight4-t-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 1,890 | 1.27e-14 | 5.58e-13 | HH 273° | 3.25e-11 | VV 213° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatMixedt4-s-off](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.88e-13 | 6.69e-12 | HH 323° | 3.42e-10 | HH 86° | 0 / 722 / 384 | 722 | 0 | 0 |
| [coatMixedt4-t-off](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.64e-14 | 5.86e-13 | HH 54° | 1.65e-11 | HH 126° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMixedt4-w-off](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 8.97e-14 | 3.81e-13 | HH 216° | 7.82e-11 | VV 1° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMixedt4-s-auto](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.88e-13 | 6.7e-12 | HH 321° | 3.42e-10 | HH 87° | 0 / 722 / 385 | 722 | 0 | 0 |
| [coatMixedt4-t-auto](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.64e-14 | 6.01e-13 | HH 57° | 1.77e-11 | HH 126° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMixedt4-w-auto](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 8.97e-14 | 4.1e-13 | HH 317° | 7.82e-11 | VV 1° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatMixedt4-s-qr](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.88e-13 | 6.69e-12 | HH 323° | 3.42e-10 | HH 86° | 0 / 722 / 384 | 722 | 4 | 0 |
| [coatMixedt4-w-qr](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 8.97e-14 | 3.81e-13 | HH 216° | 7.82e-11 | VV 1° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatMixedt4-t-qr](../results/columns/coatMixedt4-lu.csv.gz) | 2,133 | 1.64e-14 | 5.86e-13 | HH 54° | 1.65e-11 | HH 126° | 0 / 0 / 0 | 0 | 4 | 0 |

## 09 · degree

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coatP2-s-off](../results/columns/coatP2-lu.csv.gz) | 3,008 | 4.7e-13 | 1.99e-12 | HH 307° | 6.9e-12 | VV 106° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatP2-t-off](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.83e-14 | 2.71e-13 | HH 41° | 1.04e-12 | HH 324° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP2-w-off](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.8e-13 | 3.58e-13 | HH 350° | 9.28e-12 | VV 6° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP2-s-auto](../results/columns/coatP2-lu.csv.gz) | 3,008 | 4.7e-13 | 2.26e-12 | HH 253° | 1.23e-11 | HH 253° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatP2-t-auto](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.83e-14 | 6.18e-13 | HH 253° | 1.06e-11 | HH 253° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP2-w-auto](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.8e-13 | 6.48e-13 | HH 253° | 9.86e-12 | HH 253° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP2-s-qr](../results/columns/coatP2-lu.csv.gz) | 3,008 | 4.7e-13 | 1.99e-12 | HH 303° | 6.9e-12 | VV 106° | 0 / 361 / 0 | 361 | 4 | 0 |
| [coatP2-w-qr](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.8e-13 | 3.59e-13 | HH 354° | 9.28e-12 | VV 6° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatP2-t-qr](../results/columns/coatP2-lu.csv.gz) | 3,008 | 2.83e-14 | 2.72e-13 | HH 37° | 1.01e-12 | HH 324° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatP3-s-off](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.13e-13 | 6.33e-12 | HH 139° | 1.49e-11 | HH 350° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatP3-t-off](../results/columns/coatP3-lu.csv.gz) | 4,512 | 2.22e-14 | 3.56e-13 | HH 150° | 2.27e-12 | VV 262° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP3-w-off](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.12e-13 | 9.72e-13 | HH 134° | 1.53e-11 | VV 337° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP3-s-auto](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.13e-13 | 6.58e-12 | HH 97° | 1.49e-11 | HH 170° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatP3-t-auto](../results/columns/coatP3-lu.csv.gz) | 4,512 | 2.22e-14 | 9.35e-13 | HH 26° | 6.68e-12 | HH 268° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatP3-w-auto](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.12e-13 | 1.44e-12 | HH 26° | 1.53e-11 | VV 337° | 0 / 282 / 0 | 282 | 0 | 0 |
| [coatP3-s-qr](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.13e-13 | 6.33e-12 | HH 139° | 1.49e-11 | HH 350° | 0 / 722 / 0 | 722 | 4 | 0 |
| [coatP3-w-qr](../results/columns/coatP3-lu.csv.gz) | 4,512 | 3.12e-13 | 9.72e-13 | HH 134° | 1.53e-11 | VV 337° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatP3-t-qr](../results/columns/coatP3-lu.csv.gz) | 4,512 | 2.22e-14 | 3.56e-13 | HH 150° | 2.28e-12 | VV 262° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewP2-s-off](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.03e-13 | 2.22e-12 | HH 247° | 6.49e-12 | VV 185° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatSkewP2-t-off](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.47e-14 | 2.26e-13 | HH 223° | 7.03e-13 | VV 89° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP2-w-off](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 1.4e-13 | 3.1e-13 | HH 192° | 2.48e-12 | VV 100° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP2-s-auto](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.03e-13 | 2.58e-12 | HH 253° | 7.5e-12 | HH 211° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatSkewP2-t-auto](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.47e-14 | 6.08e-13 | HH 346° | 5.12e-12 | HH 211° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP2-w-auto](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 1.4e-13 | 6.88e-13 | HH 346° | 5.07e-12 | HH 210° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP2-s-qr](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.03e-13 | 2.22e-12 | HH 247° | 6.49e-12 | VV 185° | 0 / 361 / 0 | 361 | 4 | 0 |
| [coatSkewP2-w-qr](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 1.4e-13 | 3.1e-13 | HH 192° | 2.48e-12 | VV 104° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewP2-t-qr](../results/columns/coatSkewP2-lu.csv.gz) | 3,000 | 2.47e-14 | 2.26e-13 | HH 223° | 7.04e-13 | VV 89° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewP3-s-off](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.9e-13 | 4.86e-12 | HH 315° | 9.26e-12 | HH 130° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatSkewP3-t-off](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 2.57e-14 | 6.24e-13 | HH 242° | 2.14e-12 | VV 277° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP3-w-off](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.19e-12 | 9.45e-13 | HH 155° | 6.58e-11 | VV 148° | 103 / 0 / 0 | 103 | 0 | 0 |
| [coatSkewP3-s-auto](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.9e-13 | 6.48e-12 | HH 317° | 1.76e-11 | HH 155° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatSkewP3-t-auto](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 2.57e-14 | 2.2e-12 | HH 317° | 1.28e-11 | HH 316° | 0 / 76 / 0 | 76 | 0 | 0 |
| [coatSkewP3-w-auto](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.19e-12 | 2.42e-12 | HH 317° | 6.58e-11 | VV 148° | 103 / 266 / 0 | 279 | 0 | 0 |
| [coatSkewP3-s-qr](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.9e-13 | 4.86e-12 | HH 315° | 9.26e-12 | HH 130° | 0 / 722 / 0 | 722 | 4 | 0 |
| [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 1.19e-12 | 9.45e-13 | HH 155° | 6.58e-11 | VV 148° | 103 / 0 / 0 | 103 | 4 | 0 |
| [coatSkewP3-t-qr](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 2.57e-14 | 6.24e-13 | HH 242° | 2.14e-12 | VV 277° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighP2-s-off](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 7.3e-14 | 9.64e-12 | HH 132° | 8.64e-10 | HH 262° | 0 / 722 / 489 | 722 | 0 | 0 |
| [coatHighP2-t-off](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 2.03e-14 | 7.94e-13 | HH 272° | 5.21e-11 | HH 14° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighP2-w-off](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 4.97e-14 | 7.85e-13 | HH 235° | 9.53e-11 | HH 244° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighP2-s-auto](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 7.3e-14 | 9.64e-12 | HH 132° | 8.61e-10 | HH 263° | 0 / 722 / 489 | 722 | 0 | 0 |
| [coatHighP2-t-auto](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 2.03e-14 | 8.11e-13 | HH 269° | 7.4e-11 | HH 193° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighP2-w-auto](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 4.97e-14 | 8.17e-13 | HH 235° | 1.09e-10 | HH 236° | 0 / 0 / 18 | 18 | 0 | 0 |
| [coatHighP2-s-qr](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 7.3e-14 | 9.64e-12 | HH 132° | 8.64e-10 | HH 262° | 0 / 722 / 489 | 722 | 4 | 0 |
| [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 4.97e-14 | 7.85e-13 | HH 235° | 9.53e-11 | HH 244° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighP2-t-qr](../results/columns/coatHighP2-lu.csv.gz) | 3,024 | 2.03e-14 | 7.94e-13 | HH 272° | 5.21e-11 | HH 14° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighP3-s-off](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 1.72e-13 | 2.38e-11 | HH 157° | 1.54e-09 | HH 258° | 0 / 722 / 722 | 722 | 0 | 0 |
| [coatHighP3-t-off](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 2.9e-14 | 1.8e-12 | HH 259° | 1.8e-10 | VV 181° | 0 / 361 / 275 | 500 | 0 | 0 |
| [coatHighP3-w-off](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 6.58e-14 | 2.02e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 149 | 510 | 0 | 0 |
| [coatHighP3-s-auto](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 1.72e-13 | 2.38e-11 | HH 157° | 1.54e-09 | HH 259° | 0 / 722 / 722 | 722 | 0 | 0 |
| [coatHighP3-t-auto](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 2.9e-14 | 1.84e-12 | HH 253° | 1.8e-10 | VV 180° | 0 / 361 / 276 | 500 | 0 | 0 |
| [coatHighP3-w-auto](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 6.58e-14 | 2.07e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 172 | 510 | 0 | 0 |
| [coatHighP3-s-qr](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 1.72e-13 | 2.38e-11 | HH 157° | 1.54e-09 | HH 258° | 0 / 722 / 722 | 722 | 4 | 0 |
| [coatHighP3-w-qr](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 6.58e-14 | 2.02e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 149 | 510 | 4 | 0 |
| [coatHighP3-t-qr](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 2.9e-14 | 1.8e-12 | HH 259° | 1.8e-10 | VV 180° | 0 / 361 / 275 | 500 | 4 | 0 |

## 10 · frequency

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coatLargef620-s-auto](../results/columns/coatLargef620-lu.csv.gz) | 5,832 | 3.5e-13 | 7.6e-12 | HH 211° | 1.3e-11 | VV 314° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatLargef620-w-off](../results/columns/coatLargef620-lu.csv.gz) | 5,832 | 1.35e-13 | 7.26e-13 | HH 245° | 6.1e-12 | VV 276° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatLargef620-w-auto](../results/columns/coatLargef620-lu.csv.gz) | 5,832 | 1.35e-13 | 2.1e-12 | HH 211° | 1.13e-11 | HH 211° | 0 / 210 / 0 | 210 | 0 | 0 |
| [coatLargef620-w-qr](../results/columns/coatLargef620-lu.csv.gz) | 5,832 | 1.35e-13 | 7.26e-13 | HH 245° | 6.1e-12 | VV 276° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatLargef620-t-qr](../results/columns/coatLargef620-lu.csv.gz) | 5,832 | 1.32e-14 | 2.52e-13 | HH 59° | 4.24e-13 | VV 281° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatLargef1350-s-auto](../results/columns/coatLargef1350-lu.csv.gz) | 5,832 | 2.12e-13 | 6.45e-12 | HH 82° | 4.2e-11 | HH 124° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatLargef1350-w-off](../results/columns/coatLargef1350-lu.csv.gz) | 5,832 | 1.18e-13 | 4.04e-13 | HH 274° | 1.32e-11 | VV 188° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatLargef1350-w-auto](../results/columns/coatLargef1350-lu.csv.gz) | 5,832 | 1.18e-13 | 4.19e-12 | HH 82° | 3.94e-11 | HH 124° | 0 / 167 / 0 | 167 | 0 | 0 |
| [coatLargef1350-w-qr](../results/columns/coatLargef1350-lu.csv.gz) | 5,832 | 1.18e-13 | 4.04e-13 | HH 274° | 1.32e-11 | VV 188° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatLargef1350-t-qr](../results/columns/coatLargef1350-lu.csv.gz) | 5,832 | 1.86e-14 | 2.62e-13 | HH 46° | 2.88e-12 | VV 26° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatLargef2000-s-auto](../results/columns/coatLargef2000-lu.csv.gz) | 5,832 | 1.7e-13 | 3.26e-12 | HH 254° | 4.18e-11 | HH 254° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatLargef2000-w-off](../results/columns/coatLargef2000-lu.csv.gz) | 5,832 | 2.16e-13 | 3.5e-13 | HH 102° | 8.44e-12 | VV 23° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatLargef2000-w-auto](../results/columns/coatLargef2000-lu.csv.gz) | 5,832 | 2.16e-13 | 1.5e-12 | HH 6° | 4.12e-11 | HH 254° | 0 / 33 / 0 | 33 | 0 | 0 |
| [coatLargef2000-w-qr](../results/columns/coatLargef2000-lu.csv.gz) | 5,832 | 2.16e-13 | 3.5e-13 | HH 102° | 8.44e-12 | VV 23° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatLargef2000-t-qr](../results/columns/coatLargef2000-lu.csv.gz) | 5,832 | 1.61e-14 | 1.68e-13 | HH 279° | 1.2e-12 | VV 113° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHighf620-s-auto](../results/columns/coatSkewHighf620-lu.csv.gz) | 1,897 | 3.64e-13 | 9.58e-12 | HH 65° | 5.74e-10 | VV 150° | 0 / 722 / 438 | 722 | 0 | 0 |
| [coatSkewHighf620-w-off](../results/columns/coatSkewHighf620-lu.csv.gz) | 1,897 | 3.93e-14 | 6.48e-13 | HH 276° | 2.33e-11 | VV 190° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHighf620-w-auto](../results/columns/coatSkewHighf620-lu.csv.gz) | 1,897 | 3.93e-14 | 7.86e-13 | HH 269° | 2.25e-11 | VV 185° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHighf620-w-qr](../results/columns/coatSkewHighf620-lu.csv.gz) | 1,897 | 3.93e-14 | 6.48e-13 | HH 276° | 2.25e-11 | VV 185° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHighf620-t-qr](../results/columns/coatSkewHighf620-lu.csv.gz) | 1,897 | 9.97e-15 | 9.89e-13 | HH 255° | 1.18e-11 | VV 92° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHighf1350-s-auto](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1,886 | 8.47e-14 | 7.88e-12 | HH 261° | 6.24e-10 | HH 344° | 0 / 722 / 404 | 722 | 0 | 0 |
| [coatSkewHighf1350-w-off](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1,886 | 9.12e-14 | 4.99e-13 | HH 323° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 0 | 0 |
| [coatSkewHighf1350-w-auto](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1,886 | 9.12e-14 | 5e-13 | HH 328° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 0 | 0 |
| [coatSkewHighf1350-w-qr](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1,886 | 9.12e-14 | 4.99e-13 | HH 323° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 4 | 0 |
| [coatSkewHighf1350-t-qr](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1,886 | 9.37e-15 | 7.6e-13 | HH 313° | 5.31e-11 | HH 52° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHighf2000-s-auto](../results/columns/coatSkewHighf2000-lu.csv.gz) | 1,882 | 9.89e-14 | 4.98e-12 | HH 9° | 3.34e-10 | VV 188° | 0 / 653 / 369 | 709 | 0 | 0 |
| [coatSkewHighf2000-w-off](../results/columns/coatSkewHighf2000-lu.csv.gz) | 1,882 | 4.83e-14 | 3.19e-13 | HH 283° | 5.54e-11 | HH 165° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHighf2000-w-auto](../results/columns/coatSkewHighf2000-lu.csv.gz) | 1,882 | 4.83e-14 | 3.19e-13 | HH 284° | 5.96e-11 | HH 162° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewHighf2000-w-qr](../results/columns/coatSkewHighf2000-lu.csv.gz) | 1,882 | 4.83e-14 | 3.19e-13 | HH 283° | 5.54e-11 | HH 165° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewHighf2000-t-qr](../results/columns/coatSkewHighf2000-lu.csv.gz) | 1,882 | 2.24e-14 | 4.3e-13 | HH 287° | 3.4e-11 | VV 94° | 0 / 0 / 0 | 0 | 4 | 0 |

## 11 · body

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [bodies600t4-s-off](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 1.84e-13 | 1.54e-12 | VV 73° | 1.48e-11 | VV 79° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodies600t4-s-auto](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 1.84e-13 | 1.54e-12 | VV 73° | 1.48e-11 | VV 80° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodies600t4-w-off](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 2.7e-14 | 3.73e-14 | HH 267° | 2.82e-12 | VV 65° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies600t4-w-auto](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 2.71e-14 | 3.56e-14 | HH 267° | 2.82e-12 | VV 66° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies600t4-s-qr](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 1.84e-13 | 1.54e-12 | VV 73° | 1.48e-11 | VV 80° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodies600t4-w-qr](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 2.71e-14 | 3.56e-14 | HH 267° | 2.82e-12 | VV 66° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies600t4-w-idle](../results/columns/bodies600t4-lu.csv.gz) | 4,348 | 2.71e-14 | 3.56e-14 | HH 267° | 2.82e-12 | VV 66° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies100mmt4-s-off](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 1.94e-13 | 1.66e-12 | VV 333° | 8.13e-12 | VV 290° | 0 / 713 / 0 | 713 | 0 | 0 |
| [bodies100mmt4-s-auto](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 1.94e-13 | 1.66e-12 | VV 333° | 8.13e-12 | VV 290° | 0 / 713 / 0 | 713 | 0 | 0 |
| [bodies100mmt4-w-off](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 2.13e-14 | 5.58e-14 | VV 134° | 1.57e-12 | VV 269° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies100mmt4-w-auto](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 2.13e-14 | 2.99e-14 | HH 185° | 1.57e-12 | VV 269° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies100mmt4-s-qr](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 1.94e-13 | 1.66e-12 | VV 333° | 8.13e-12 | VV 290° | 0 / 713 / 0 | 713 | 0 | 0 |
| [bodies100mmt4-w-qr](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 2.13e-14 | 2.99e-14 | HH 185° | 1.57e-12 | VV 269° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodies100mmt4-w-idle](../results/columns/bodies100mmt4-lu.csv.gz) | 4,348 | 2.13e-14 | 2.99e-14 | HH 185° | 1.57e-12 | VV 269° | 0 / 0 / 0 | 0 | 0 | 0 |
| [tilted60t4-s-off](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 5.14e-13 | 2.05e-14 | VV 279° | 1.79e-10 | HH 185° | 0 / 0 / 82 | 82 | 0 | 0 |
| [tilted60t4-s-auto](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 5.14e-13 | 2.05e-14 | VV 279° | 1.79e-10 | HH 185° | 0 / 0 / 82 | 82 | 0 | 0 |
| [tilted60t4-w-off](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 2.2e-14 | 6.17e-15 | HH 311° | 2.73e-11 | HH 184° | 0 / 0 / 0 | 0 | 0 | 0 |
| [tilted60t4-w-auto](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 2.2e-14 | 6.17e-15 | HH 311° | 2.73e-11 | HH 184° | 0 / 0 / 0 | 0 | 0 | 0 |
| [tilted60t4-s-qr](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 5.14e-13 | 2.05e-14 | VV 279° | 1.79e-10 | HH 185° | 0 / 0 / 82 | 82 | 2 | 0 |
| [tilted60t4-w-qr](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 2.2e-14 | 6.17e-15 | HH 311° | 2.73e-11 | HH 184° | 0 / 0 / 0 | 0 | 2 | 0 |
| [tilted60t4-w-idle](../results/columns/tilted60t4-lu.csv.gz) | 4,473 | 2.2e-14 | 6.17e-15 | HH 311° | 2.73e-11 | HH 184° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-s-off](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 7.66e-16 | 1.5e-13 | VV 111° | 1.92e-12 | VV 75° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-s-auto](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 7.66e-16 | 1.5e-13 | VV 111° | 1.95e-12 | VV 73° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-w-off](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 1.17e-15 | 2.22e-14 | VV 331° | 2.76e-12 | VV 172° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-w-auto](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 1.17e-15 | 2.04e-14 | VV 341° | 2.76e-12 | VV 174° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-s-qr](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 7.66e-16 | 1.5e-13 | VV 111° | 1.95e-12 | VV 73° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-w-qr](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 1.17e-15 | 2.04e-14 | VV 341° | 2.76e-12 | VV 174° | 0 / 0 / 0 | 0 | 0 | 0 |
| [magnetict4-w-idle](../results/columns/magnetict4-lu.csv.gz) | 2,172 | 1.17e-15 | 2.04e-14 | VV 341° | 2.76e-12 | VV 174° | 0 / 0 / 0 | 0 | 0 | 0 |
| [nestedt4-s-off](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 9.24e-14 | 1.19e-12 | VV 326° | 4.36e-12 | VV 287° | 0 / 361 / 0 | 361 | 0 | 0 |
| [nestedt4-s-auto](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 9.24e-14 | 1.19e-12 | VV 326° | 4.36e-12 | VV 287° | 0 / 361 / 0 | 361 | 0 | 0 |
| [nestedt4-w-off](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 5.89e-14 | 5.05e-14 | VV 290° | 1.22e-12 | HH 232° | 0 / 0 / 0 | 0 | 0 | 0 |
| [nestedt4-w-auto](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 5.9e-14 | 3.75e-14 | VV 273° | 1.23e-12 | HH 232° | 0 / 0 / 0 | 0 | 0 | 0 |
| [nestedt4-s-qr](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 9.24e-14 | 1.19e-12 | VV 326° | 4.36e-12 | VV 287° | 0 / 361 / 0 | 361 | 4 | 0 |
| [nestedt4-w-qr](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 5.9e-14 | 3.75e-14 | VV 273° | 1.23e-12 | HH 232° | 0 / 0 / 0 | 0 | 4 | 0 |
| [nestedt4-w-idle](../results/columns/nestedt4-lu.csv.gz) | 2,588 | 5.9e-14 | 3.75e-14 | VV 273° | 1.23e-12 | HH 232° | 0 / 0 / 0 | 0 | 0 | 0 |

## 12 · foil9

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [air9t4-s-auto](../results/columns/air9t4-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 0° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t4-s-idle](../results/columns/air9t4-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 0° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t4-s-qr](../results/columns/air9t4-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 360° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air9t4-w-off](../results/columns/air9t4-lu.csv.gz) | 25,612 | 2.79e-14 | 2.15e-14 | VV 359° | 2.11e-12 | VV 58° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air9t4-w-auto](../results/columns/air9t4-lu.csv.gz) | 25,612 | 2.79e-14 | 2.14e-14 | VV 359° | 2.11e-12 | VV 58° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t4-w-idle](../results/columns/air9t4-lu.csv.gz) | 25,612 | 2.79e-14 | 2.14e-14 | VV 359° | 2.11e-12 | VV 58° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t4-w-qr](../results/columns/air9t4-lu.csv.gz) | 25,612 | 2.79e-14 | 2.14e-14 | VV 359° | 2.1e-12 | VV 58° | 0 / 0 / 0 | 0 | 4 | 0 |

## 13 · foil

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [air1t4-s-auto](../results/columns/air1t4-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air1t4-s-qr](../results/columns/air1t4-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 63° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air1t4-w-auto](../results/columns/air1t4-lu.csv.gz) | 2,940 | 7.39e-15 | 2.16e-14 | HH 253° | 7.84e-13 | HH 253° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air1t4-w-qr](../results/columns/air1t4-lu.csv.gz) | 2,940 | 7.38e-15 | 1.81e-14 | VV 356° | 6.49e-13 | VV 309° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air2t4-s-auto](../results/columns/air2t4-lu.csv.gz) | 5,730 | 1.59e-14 | 8.71e-14 | VV 180° | 8.17e-13 | VV 75° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air2t4-s-qr](../results/columns/air2t4-lu.csv.gz) | 5,730 | 1.59e-14 | 8.71e-14 | VV 180° | 8.16e-13 | VV 75° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air2t4-w-auto](../results/columns/air2t4-lu.csv.gz) | 5,730 | 4.45e-15 | 2.09e-14 | HH 324° | 4.73e-13 | HH 109° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air2t4-w-qr](../results/columns/air2t4-lu.csv.gz) | 5,730 | 4.46e-15 | 1.01e-14 | VV 174° | 3.84e-13 | VV 98° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air3t4-s-auto](../results/columns/air3t4-lu.csv.gz) | 8,608 | 1.42e-13 | 1.2e-13 | VV 1° | 2.72e-12 | VV 104° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air3t4-s-qr](../results/columns/air3t4-lu.csv.gz) | 8,608 | 1.42e-13 | 1.2e-13 | VV 1° | 2.73e-12 | VV 104° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air3t4-w-auto](../results/columns/air3t4-lu.csv.gz) | 8,608 | 7.43e-15 | 2.03e-14 | HH 335° | 1.03e-12 | VV 104° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air3t4-w-qr](../results/columns/air3t4-lu.csv.gz) | 8,608 | 7.44e-15 | 1.55e-14 | VV 359° | 1.03e-12 | VV 104° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air4t4-s-auto](../results/columns/air4t4-lu.csv.gz) | 11,392 | 4.66e-14 | 8.99e-14 | VV 180° | 2.14e-12 | HH 97° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air4t4-s-qr](../results/columns/air4t4-lu.csv.gz) | 11,392 | 4.66e-14 | 8.99e-14 | VV 180° | 1.68e-12 | VV 270° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air4t4-w-auto](../results/columns/air4t4-lu.csv.gz) | 11,392 | 5.04e-15 | 3.65e-14 | HH 354° | 2.26e-12 | HH 97° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air4t4-w-qr](../results/columns/air4t4-lu.csv.gz) | 11,392 | 5.04e-15 | 1.26e-14 | VV 183° | 4.51e-13 | HH 270° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air5t4-s-auto](../results/columns/air5t4-lu.csv.gz) | 14,282 | 3.34e-14 | 1.33e-13 | VV 1° | 3.84e-12 | HH 87° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air5t4-s-qr](../results/columns/air5t4-lu.csv.gz) | 14,282 | 3.34e-14 | 1.33e-13 | VV 1° | 3.67e-12 | VV 109° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air5t4-w-auto](../results/columns/air5t4-lu.csv.gz) | 14,282 | 1.54e-14 | 3.69e-14 | HH 2° | 1.9e-12 | HH 93° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air5t4-w-qr](../results/columns/air5t4-lu.csv.gz) | 14,282 | 1.54e-14 | 2.42e-14 | VV 359° | 1.58e-12 | VV 298° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air6t4-s-auto](../results/columns/air6t4-lu.csv.gz) | 17,060 | 8.25e-14 | 1.42e-13 | VV 360° | 4.3e-12 | HH 92° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air6t4-s-qr](../results/columns/air6t4-lu.csv.gz) | 17,060 | 8.25e-14 | 1.42e-13 | VV 0° | 3.47e-12 | HH 91° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air6t4-w-auto](../results/columns/air6t4-lu.csv.gz) | 17,060 | 1.24e-14 | 4e-14 | HH 2° | 2.22e-12 | HH 122° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air6t4-w-qr](../results/columns/air6t4-lu.csv.gz) | 17,060 | 1.24e-14 | 1.86e-14 | VV 2° | 1.84e-12 | VV 275° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air7t4-s-auto](../results/columns/air7t4-lu.csv.gz) | 19,946 | 1.96e-13 | 9.76e-14 | VV 180° | 4.46e-12 | HH 95° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air7t4-s-qr](../results/columns/air7t4-lu.csv.gz) | 19,946 | 1.38e-13 | 9.76e-14 | VV 180° | 2.04e-12 | HH 86° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air7t4-w-auto](../results/columns/air7t4-lu.csv.gz) | 19,946 | 3.52e-13 | 2.57e-14 | HH 188° | 3.76e-12 | HH 95° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air7t4-w-qr](../results/columns/air7t4-lu.csv.gz) | 19,946 | 1.76e-14 | 1.91e-14 | VV 1° | 1.47e-12 | VV 111° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air8t4-s-auto](../results/columns/air8t4-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 360° | 2.49e-12 | VV 309° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air8t4-s-qr](../results/columns/air8t4-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 0° | 2.49e-12 | VV 309° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air8t4-w-auto](../results/columns/air8t4-lu.csv.gz) | 22,730 | 4.02e-14 | 2.3e-14 | VV 47° | 4.22e-12 | VV 101° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air8t4-w-qr](../results/columns/air8t4-lu.csv.gz) | 22,730 | 4.02e-14 | 2.3e-14 | VV 47° | 4.22e-12 | VV 101° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air10t4-s-auto](../results/columns/air10t4-lu.csv.gz) | 28,402 | 2.47e-13 | 1.01e-13 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air10t4-s-qr](../results/columns/air10t4-lu.csv.gz) | 28,402 | 2.47e-13 | 1.01e-13 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air10t4-w-auto](../results/columns/air10t4-lu.csv.gz) | 28,402 | 1.57e-13 | 2e-14 | VV 163° | 2.15e-12 | VV 243° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air10t4-w-qr](../results/columns/air10t4-lu.csv.gz) | 28,402 | 1.57e-13 | 2e-14 | VV 163° | 2.15e-12 | VV 243° | 0 / 0 / 0 | 0 | 4 | 0 |

## 14 · foil1t

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [air9t1-s-auto](../results/columns/air9t1-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 0° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t1-s-qr](../results/columns/air9t1-lu.csv.gz) | 25,612 | 7.01e-14 | 1.18e-13 | VV 360° | 2.45e-12 | VV 124° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air9t1-w-auto](../results/columns/air9t1-lu.csv.gz) | 25,612 | 2.79e-14 | 2.14e-14 | VV 359° | 2.11e-12 | VV 58° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air9t1-w-qr](../results/columns/air9t1-lu.csv.gz) | 25,612 | 2.79e-14 | 2.14e-14 | VV 359° | 2.11e-12 | VV 58° | 0 / 0 / 0 | 0 | 4 | 0 |

## 15 · refinement

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [dense160-w-qr](../results/columns/dense160-lu.csv.gz) | 1,984 | 8.08e-14 | 3.37e-13 | HH 331° | 1.57e-12 | VV 188° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense160-t-qr](../results/columns/dense160-lu.csv.gz) | 1,984 | 9.73e-15 | 2.08e-13 | HH 205° | 6.89e-13 | HH 164° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense240-w-qr](../results/columns/dense240-lu.csv.gz) | 2,952 | 1.58e-13 | 3.65e-13 | HH 159° | 3.18e-12 | VV 331° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense240-t-qr](../results/columns/dense240-lu.csv.gz) | 2,952 | 1.72e-14 | 2.13e-13 | HH 161° | 2.75e-13 | VV 129° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense320-w-qr](../results/columns/dense320-lu.csv.gz) | 3,912 | 3.72e-13 | 4.37e-13 | HH 166° | 1.16e-11 | VV 318° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense320-t-qr](../results/columns/dense320-lu.csv.gz) | 3,912 | 1.57e-14 | 2.77e-13 | HH 231° | 7.23e-13 | VV 326° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense400-w-qr](../results/columns/dense400-lu.csv.gz) | 4,872 | 1.75e-13 | 4.67e-13 | HH 190° | 1.02e-11 | VV 96° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense400-t-qr](../results/columns/dense400-lu.csv.gz) | 4,872 | 1.26e-14 | 2.85e-13 | HH 235° | 1.06e-12 | VV 144° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense440-w-qr](../results/columns/dense440-lu.csv.gz) | 5,352 | 2.23e-13 | 4.56e-13 | HH 344° | 2.74e-12 | VV 225° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense440-t-qr](../results/columns/dense440-lu.csv.gz) | 5,352 | 2.75e-14 | 2.61e-13 | HH 230° | 1.5e-12 | VV 183° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense520-w-qr](../results/columns/dense520-lu.csv.gz) | 6,312 | 2.65e-13 | 6.21e-13 | HH 158° | 2.17e-11 | VV 191° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense520-t-qr](../results/columns/dense520-lu.csv.gz) | 6,312 | 3.19e-14 | 3.93e-13 | HH 304° | 1.27e-12 | VV 5° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense600-w-qr](../results/columns/dense600-lu.csv.gz) | 7,272 | 4.89e-13 | 8.64e-13 | HH 304° | 2.15e-11 | VV 251° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense600-t-qr](../results/columns/dense600-lu.csv.gz) | 7,272 | 9.21e-14 | 4.07e-13 | HH 141° | 3.22e-12 | VV 328° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense640-w-qr](../results/columns/dense640-lu.csv.gz) | 7,752 | 3.34e-13 | 1e-12 | HH 130° | 2.01e-11 | VV 295° | 0 / 21 / 0 | 21 | 4 | 0 |
| [dense640-t-qr](../results/columns/dense640-lu.csv.gz) | 7,752 | 2.36e-14 | 4.01e-13 | HH 142° | 1.59e-12 | VV 359° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense640-w-off](../results/columns/dense640-lu.csv.gz) | 7,752 | 3.34e-13 | 1e-12 | HH 130° | 2.01e-11 | VV 295° | 0 / 21 / 0 | 21 | 0 | 0 |
| [dense720-w-qr](../results/columns/dense720-lu.csv.gz) | 8,712 | 2.43e-13 | 9.59e-13 | HH 235° | 9.12e-12 | VV 86° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense720-t-qr](../results/columns/dense720-lu.csv.gz) | 8,712 | 3.5e-14 | 4.51e-13 | HH 222° | 1.6e-12 | VV 338° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense720-w-off](../results/columns/dense720-lu.csv.gz) | 8,712 | 2.43e-13 | 9.59e-13 | HH 235° | 9.13e-12 | VV 86° | 0 / 0 / 0 | 0 | 0 | 0 |
| [dense800-w-qr](../results/columns/dense800-lu.csv.gz) | 9,672 | 2.66e-13 | 1.71e-12 | HH 217° | 1.1e-11 | VV 32° | 0 / 361 / 0 | 361 | 4 | 0 |
| [dense800-t-qr](../results/columns/dense800-lu.csv.gz) | 9,672 | 3.47e-14 | 4.56e-13 | HH 230° | 1.1e-12 | VV 129° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense800-w-off](../results/columns/dense800-lu.csv.gz) | 9,672 | 2.66e-13 | 1.71e-12 | HH 217° | 1.1e-11 | VV 32° | 0 / 361 / 0 | 361 | 0 | 0 |
| [dense960-w-qr](../results/columns/dense960-lu.csv.gz) | 11,600 | 2.85e-13 | 1.75e-12 | HH 212° | 3.85e-11 | VV 217° | 0 / 361 / 0 | 361 | 4 | 0 |
| [dense960-t-qr](../results/columns/dense960-lu.csv.gz) | 11,600 | 1.2e-14 | 4.93e-13 | HH 261° | 7.14e-13 | VV 170° | 0 / 0 / 0 | 0 | 4 | 0 |
| [dense960-w-off](../results/columns/dense960-lu.csv.gz) | 11,600 | 2.85e-13 | 1.75e-12 | HH 212° | 3.85e-11 | VV 217° | 0 / 361 / 0 | 361 | 0 | 0 |

## 16 · transfer

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [bodiesHight4-s-off](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.36e-13 | 6.07e-12 | VV 128° | 3.95e-11 | HH 6° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesHight4-s-auto](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.36e-13 | 6.07e-12 | VV 128° | 3.95e-11 | HH 6° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesHight4-w-off](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.39e-14 | 5.76e-14 | HH 123° | 9.47e-12 | HH 352° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodiesHight4-w-auto](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.39e-14 | 5.76e-14 | HH 123° | 9.47e-12 | HH 352° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodiesHight4-s-qr](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.36e-13 | 6.07e-12 | VV 128° | 3.95e-11 | HH 6° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesHight4-w-qr](../results/columns/bodiesHight4-lu.csv.gz) | 4,356 | 1.39e-14 | 5.76e-14 | HH 123° | 9.47e-12 | HH 352° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodiesLarget4-s-off](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 1.43e-13 | 3.6e-12 | VV 310° | 3.41e-11 | VV 330° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesLarget4-s-auto](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 1.43e-13 | 3.6e-12 | VV 310° | 3.41e-11 | VV 330° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesLarget4-w-off](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 6.83e-14 | 8.23e-14 | VV 348° | 8.83e-12 | VV 340° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodiesLarget4-w-auto](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 6.83e-14 | 8.23e-14 | VV 348° | 8.83e-12 | VV 340° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bodiesLarget4-s-qr](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 1.43e-13 | 3.6e-12 | VV 310° | 3.41e-11 | VV 330° | 0 / 722 / 0 | 722 | 0 | 0 |
| [bodiesLarget4-w-qr](../results/columns/bodiesLarget4-lu.csv.gz) | 8,638 | 6.83e-14 | 8.23e-14 | VV 348° | 8.83e-12 | VV 340° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bridge60t4-s-off](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 1.97e-13 | 2.96e-14 | VV 215° | 5.08e-11 | VV 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bridge60t4-s-auto](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 1.97e-13 | 2.96e-14 | VV 215° | 5.08e-11 | VV 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bridge60t4-w-off](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 4.01e-14 | 6.31e-15 | VV 76° | 2.81e-11 | HH 188° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bridge60t4-w-auto](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 4.01e-14 | 6.31e-15 | VV 75° | 2.81e-11 | HH 188° | 0 / 0 / 0 | 0 | 0 | 0 |
| [bridge60t4-s-qr](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 1.97e-13 | 2.96e-14 | VV 215° | 5.08e-11 | VV 140° | 0 / 0 / 0 | 0 | 2 | 0 |
| [bridge60t4-w-qr](../results/columns/bridge60t4-lu.csv.gz) | 4,473 | 4.01e-14 | 6.31e-15 | VV 76° | 2.81e-11 | HH 188° | 0 / 0 / 0 | 0 | 2 | 0 |
| [sheet40t4-s-off](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.4e-14 | 3.55e-14 | VV 300° | 1.27e-11 | VV 287° | 0 / 0 / 0 | 0 | 0 | 0 |
| [sheet40t4-s-auto](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.4e-14 | 3.55e-14 | VV 300° | 1.27e-11 | VV 287° | 0 / 0 / 0 | 0 | 0 | 0 |
| [sheet40t4-w-off](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.16e-14 | 1.88e-14 | VV 304° | 6.3e-12 | HH 82° | 0 / 0 / 0 | 0 | 0 | 0 |
| [sheet40t4-w-auto](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.16e-14 | 1.88e-14 | VV 304° | 6.3e-12 | HH 82° | 0 / 0 / 0 | 0 | 0 | 0 |
| [sheet40t4-s-qr](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.4e-14 | 3.55e-14 | VV 300° | 1.27e-11 | VV 287° | 0 / 0 / 0 | 0 | 2 | 0 |
| [sheet40t4-w-qr](../results/columns/sheet40t4-lu.csv.gz) | 1,571 | 1.16e-14 | 1.88e-14 | VV 304° | 6.3e-12 | HH 82° | 0 / 0 / 0 | 0 | 2 | 0 |
| [rotated80t4-s-off](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 1.96e-13 | 8.76e-13 | VV 7° | 1.48e-11 | VV 334° | 0 / 0 / 0 | 0 | 0 | 0 |
| [rotated80t4-s-auto](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 1.96e-13 | 8.76e-13 | VV 7° | 1.48e-11 | VV 334° | 0 / 0 / 0 | 0 | 0 | 0 |
| [rotated80t4-w-off](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 6.94e-14 | 6.04e-14 | VV 208° | 3.81e-12 | VV 259° | 0 / 0 / 0 | 0 | 0 | 0 |
| [rotated80t4-w-auto](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 6.94e-14 | 5.9e-14 | VV 138° | 3.93e-12 | VV 256° | 0 / 0 / 0 | 0 | 0 | 0 |
| [rotated80t4-s-qr](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 1.96e-13 | 8.76e-13 | VV 7° | 1.48e-11 | VV 334° | 0 / 0 / 0 | 0 | 0 | 0 |
| [rotated80t4-w-qr](../results/columns/rotated80t4-lu.csv.gz) | 2,904 | 6.94e-14 | 5.9e-14 | VV 138° | 3.93e-12 | VV 256° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-s-off](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 3.97e-14 | 1.51e-13 | HH 46° | 7.54e-11 | VV 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-s-auto](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 3.97e-14 | 1.51e-13 | HH 46° | 7.53e-11 | VV 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-w-off](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 6.15e-14 | 1.62e-14 | HH 48° | 7.41e-11 | VV 90° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-w-auto](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 6.15e-14 | 1.62e-14 | HH 48° | 7.41e-11 | VV 91° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-s-qr](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 3.97e-14 | 1.51e-13 | HH 46° | 7.53e-11 | VV 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [slabs4t4-w-qr](../results/columns/slabs4t4-lu.csv.gz) | 5,276 | 6.15e-14 | 1.62e-14 | HH 48° | 7.41e-11 | VV 91° | 0 / 0 / 0 | 0 | 0 | 0 |

## 17 · circle

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [circleN64-s-auto](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN64-s-qr](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN64-w-off](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN64-w-auto](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN64-w-qr](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN64-t-qr](../results/columns/circleN64-lu.csv.gz) | 192 | 1.4e-16 | 1.35e-15 | HH 161° | 2.86e-14 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-s-auto](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-s-qr](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-w-off](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-w-auto](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-w-qr](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN128-t-qr](../results/columns/circleN128-lu.csv.gz) | 384 | 1.43e-16 | 1.84e-14 | HH 357° | 1.64e-13 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-s-auto](../results/columns/circleN256-lu.csv.gz) | 768 | 1.53e-15 | 1.36e-14 | VV 116° | 1.15e-13 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-s-qr](../results/columns/circleN256-lu.csv.gz) | 768 | 1.53e-15 | 1.36e-14 | VV 116° | 1.15e-13 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-w-off](../results/columns/circleN256-lu.csv.gz) | 768 | 8.25e-16 | 1.36e-14 | VV 116° | 1.3e-14 | VV 118° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-w-auto](../results/columns/circleN256-lu.csv.gz) | 768 | 1.53e-15 | 1.36e-14 | VV 116° | 1.15e-13 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-w-qr](../results/columns/circleN256-lu.csv.gz) | 768 | 1.53e-15 | 1.36e-14 | VV 116° | 1.15e-13 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN256-t-qr](../results/columns/circleN256-lu.csv.gz) | 768 | 1.53e-15 | 1.36e-14 | VV 116° | 1.15e-13 | HH 261° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN512-s-auto](../results/columns/circleN512-lu.csv.gz) | 1,536 | 1.33e-13 | 1.06e-12 | HH 93° | 2.64e-12 | VV 36° | 0 / 87 / 0 | 87 | 0 | 0 |
| [circleN512-s-qr](../results/columns/circleN512-lu.csv.gz) | 1,536 | 1.33e-13 | 1.06e-12 | HH 93° | 2.64e-12 | VV 36° | 0 / 87 / 0 | 87 | 2 | 0 |
| [circleN512-w-off](../results/columns/circleN512-lu.csv.gz) | 1,536 | 6.05e-14 | 2.45e-13 | HH 50° | 5e-13 | VV 274° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN512-w-auto](../results/columns/circleN512-lu.csv.gz) | 1,536 | 6.05e-14 | 2.45e-13 | HH 50° | 4.98e-13 | VV 274° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN512-w-qr](../results/columns/circleN512-lu.csv.gz) | 1,536 | 6.05e-14 | 2.45e-13 | HH 50° | 4.99e-13 | VV 274° | 0 / 0 / 0 | 0 | 2 | 0 |
| [circleN512-t-qr](../results/columns/circleN512-lu.csv.gz) | 1,536 | 9.78e-15 | 1.26e-13 | HH 318° | 1.13e-13 | VV 128° | 0 / 0 / 0 | 0 | 2 | 0 |
| [circleN1024-s-auto](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 1.87e-13 | 1.37e-12 | HH 24° | 2.67e-12 | VV 310° | 0 / 361 / 0 | 361 | 0 | 0 |
| [circleN1024-s-qr](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 1.87e-13 | 1.36e-12 | HH 34° | 2.67e-12 | VV 310° | 0 / 361 / 0 | 361 | 4 | 0 |
| [circleN1024-w-off](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 9.46e-14 | 3.36e-13 | HH 78° | 2.43e-12 | VV 311° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN1024-w-auto](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 9.47e-14 | 3.67e-13 | HH 346° | 2.43e-12 | VV 311° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleN1024-w-qr](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 9.46e-14 | 3.36e-13 | HH 78° | 2.43e-12 | VV 311° | 0 / 0 / 0 | 0 | 4 | 0 |
| [circleN1024-t-qr](../results/columns/circleN1024-lu.csv.gz) | 3,072 | 3.58e-14 | 1.88e-13 | HH 50° | 6.51e-13 | VV 110° | 0 / 0 / 0 | 0 | 4 | 0 |
| [circleMagN64-s-auto](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN64-s-qr](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN64-w-off](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN64-w-auto](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN64-w-qr](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN64-t-qr](../results/columns/circleMagN64-lu.csv.gz) | 192 | 1.09e-16 | 4.86e-16 | HH 119° | 1.17e-14 | HH 28° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-s-auto](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-s-qr](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-w-off](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-w-auto](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-w-qr](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN128-t-qr](../results/columns/circleMagN128-lu.csv.gz) | 384 | 1.86e-16 | 9.06e-15 | HH 349° | 1.34e-13 | HH 15° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-s-auto](../results/columns/circleMagN256-lu.csv.gz) | 768 | 1.2e-15 | 2.79e-14 | HH 243° | 2.95e-13 | HH 136° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-s-qr](../results/columns/circleMagN256-lu.csv.gz) | 768 | 1.2e-15 | 2.79e-14 | HH 243° | 2.95e-13 | HH 136° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-w-off](../results/columns/circleMagN256-lu.csv.gz) | 768 | 5.34e-16 | 3.51e-14 | HH 316° | 5.62e-13 | HH 318° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-w-auto](../results/columns/circleMagN256-lu.csv.gz) | 768 | 1.2e-15 | 2.79e-14 | HH 243° | 2.95e-13 | HH 136° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-w-qr](../results/columns/circleMagN256-lu.csv.gz) | 768 | 1.2e-15 | 2.79e-14 | HH 243° | 2.95e-13 | HH 136° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN256-t-qr](../results/columns/circleMagN256-lu.csv.gz) | 768 | 1.2e-15 | 2.79e-14 | HH 243° | 2.95e-13 | HH 136° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN512-s-auto](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 3.14e-13 | 1.14e-12 | HH 195° | 6.82e-12 | VV 23° | 0 / 163 / 0 | 163 | 0 | 0 |
| [circleMagN512-s-qr](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 3.14e-13 | 1.14e-12 | HH 195° | 6.82e-12 | VV 23° | 0 / 163 / 0 | 163 | 2 | 0 |
| [circleMagN512-w-off](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 1.93e-13 | 2.42e-13 | HH 237° | 4.24e-12 | VV 233° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN512-w-auto](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 1.93e-13 | 2.48e-13 | HH 257° | 4.24e-12 | VV 233° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN512-w-qr](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 1.93e-13 | 2.42e-13 | HH 237° | 4.24e-12 | VV 233° | 0 / 0 / 0 | 0 | 2 | 0 |
| [circleMagN512-t-qr](../results/columns/circleMagN512-lu.csv.gz) | 1,536 | 1.6e-14 | 1.67e-13 | HH 288° | 3.41e-13 | VV 167° | 0 / 0 / 0 | 0 | 2 | 0 |
| [circleMagN1024-s-auto](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 7.89e-14 | 1.83e-12 | HH 129° | 2.17e-12 | VV 18° | 0 / 361 / 0 | 361 | 0 | 0 |
| [circleMagN1024-s-qr](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 7.88e-14 | 1.84e-12 | HH 129° | 2.17e-12 | VV 18° | 0 / 361 / 0 | 361 | 4 | 0 |
| [circleMagN1024-w-off](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 2.13e-13 | 3.65e-13 | HH 333° | 2.83e-12 | HH 243° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN1024-w-auto](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 2.13e-13 | 3.99e-13 | HH 346° | 3.25e-12 | HH 252° | 0 / 0 / 0 | 0 | 0 | 0 |
| [circleMagN1024-w-qr](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 2.13e-13 | 3.65e-13 | HH 333° | 2.83e-12 | HH 243° | 0 / 0 / 0 | 0 | 4 | 0 |
| [circleMagN1024-t-qr](../results/columns/circleMagN1024-lu.csv.gz) | 3,072 | 3.14e-14 | 2.14e-13 | HH 306° | 4.1e-13 | VV 312° | 0 / 0 / 0 | 0 | 4 | 0 |

## 18 · pstress

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [p2c210-s-auto](../results/columns/p2c210-lu.csv.gz) | 5,168 | 1.77e-13 | 4.06e-12 | HH 209° | 1.06e-11 | HH 248° | 0 / 722 / 0 | 722 | 0 | 0 |
| [p2c210-w-off](../results/columns/p2c210-lu.csv.gz) | 5,168 | 2.59e-13 | 3.9e-13 | HH 158° | 1.94e-11 | VV 0° | 0 / 0 / 0 | 0 | 0 | 0 |
| [p2c210-w-auto](../results/columns/p2c210-lu.csv.gz) | 5,168 | 2.59e-13 | 8.56e-13 | HH 270° | 1.94e-11 | VV 0° | 0 / 0 / 0 | 0 | 0 | 0 |
| [p2c210-w-qr](../results/columns/p2c210-lu.csv.gz) | 5,168 | 2.59e-13 | 3.9e-13 | HH 158° | 1.94e-11 | VV 0° | 0 / 0 / 0 | 0 | 4 | 0 |
| [p2c210-t-auto](../results/columns/p2c210-lu.csv.gz) | 5,168 | 2.46e-14 | 8.07e-13 | HH 270° | 1.07e-11 | HH 248° | 0 / 0 / 0 | 0 | 0 | 0 |
| [p2c210-t-qr](../results/columns/p2c210-lu.csv.gz) | 5,168 | 2.46e-14 | 3.17e-13 | HH 219° | 8.01e-13 | VV 332° | 0 / 0 / 0 | 0 | 4 | 0 |
| [p3c190-s-auto](../results/columns/p3c190-lu.csv.gz) | 7,032 | 2.38e-13 | 1.18e-11 | HH 269° | 3.18e-11 | HH 169° | 0 / 722 / 0 | 722 | 0 | 0 |
| [p3c190-w-off](../results/columns/p3c190-lu.csv.gz) | 7,032 | 1.81e-13 | 1.42e-12 | HH 122° | 2.53e-11 | VV 348° | 0 / 361 / 0 | 361 | 0 | 0 |
| [p3c190-w-auto](../results/columns/p3c190-lu.csv.gz) | 7,032 | 1.81e-13 | 2.33e-12 | HH 269° | 2.76e-11 | HH 268° | 0 / 361 / 0 | 361 | 0 | 0 |
| [p3c190-w-qr](../results/columns/p3c190-lu.csv.gz) | 7,032 | 1.81e-13 | 1.42e-12 | HH 122° | 2.53e-11 | VV 347° | 0 / 361 / 0 | 361 | 4 | 0 |
| [p3c190-t-auto](../results/columns/p3c190-lu.csv.gz) | 7,032 | 2.34e-14 | 1.48e-12 | HH 269° | 2.4e-11 | HH 268° | 0 / 16 / 0 | 16 | 0 | 0 |
| [p3c190-t-qr](../results/columns/p3c190-lu.csv.gz) | 7,032 | 2.34e-14 | 5.05e-13 | HH 308° | 3.04e-12 | HH 201° | 0 / 0 / 0 | 0 | 4 | 0 |
| [p2c260-s-auto](../results/columns/p2c260-lu.csv.gz) | 6,384 | 4.28e-13 | 6.99e-12 | HH 2° | 2.27e-11 | HH 169° | 0 / 722 / 0 | 722 | 0 | 0 |
| [p2c260-w-off](../results/columns/p2c260-lu.csv.gz) | 6,384 | 5.82e-13 | 7.92e-13 | HH 123° | 8.31e-12 | VV 331° | 0 / 0 / 0 | 0 | 0 | 0 |
| [p2c260-w-auto](../results/columns/p2c260-lu.csv.gz) | 6,384 | 5.82e-13 | 2.13e-12 | HH 27° | 9.95e-12 | HH 254° | 0 / 261 / 0 | 261 | 0 | 0 |
| [p2c260-w-qr](../results/columns/p2c260-lu.csv.gz) | 6,384 | 5.82e-13 | 7.92e-13 | HH 123° | 8.31e-12 | VV 331° | 0 / 0 / 0 | 0 | 4 | 0 |
| [p2c260-t-auto](../results/columns/p2c260-lu.csv.gz) | 6,384 | 1.77e-14 | 1.76e-12 | HH 27° | 8.95e-12 | HH 270° | 0 / 128 / 0 | 128 | 0 | 0 |
| [p2c260-t-qr](../results/columns/p2c260-lu.csv.gz) | 6,384 | 1.77e-14 | 4.16e-13 | HH 226° | 1.26e-12 | VV 198° | 0 / 0 / 0 | 0 | 4 | 0 |
| [p3c250-s-auto](../results/columns/p3c250-lu.csv.gz) | 9,216 | 2.22e-13 | 1.16e-11 | HH 62° | 2.58e-11 | HH 6° | 0 / 722 / 0 | 722 | 0 | 0 |
| [p3c250-w-off](../results/columns/p3c250-lu.csv.gz) | 9,216 | 3.53e-13 | 2.04e-12 | HH 227° | 1.4e-11 | VV 302° | 0 / 361 / 0 | 361 | 0 | 0 |
| [p3c250-w-auto](../results/columns/p3c250-lu.csv.gz) | 9,216 | 3.53e-13 | 3.21e-12 | HH 253° | 1.77e-11 | HH 186° | 0 / 361 / 0 | 361 | 0 | 0 |
| [p3c250-w-qr](../results/columns/p3c250-lu.csv.gz) | 9,216 | 3.53e-13 | 2.04e-12 | HH 227° | 1.4e-11 | VV 302° | 0 / 361 / 0 | 361 | 4 | 0 |
| [p3c250-t-auto](../results/columns/p3c250-lu.csv.gz) | 9,216 | 3.93e-14 | 2.21e-12 | HH 63° | 1.66e-11 | HH 187° | 0 / 303 / 0 | 303 | 0 | 0 |
| [p3c250-t-qr](../results/columns/p3c250-lu.csv.gz) | 9,216 | 3.93e-14 | 9.45e-13 | HH 320° | 2.39e-12 | HH 145° | 0 / 0 / 0 | 0 | 4 | 0 |

## 19 · contrast

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [cf250coatHigh-s-auto](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 7.36e-14 | 9.76e-12 | HH 332° | 9.25e-12 | HH 273° | 0 / 722 / 0 | 722 | 0 | 0 |
| [cf250coatHigh-w-off](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 6.48e-14 | 9.45e-13 | HH 5° | 4.68e-12 | VV 37° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatHigh-w-auto](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 6.48e-14 | 1.23e-12 | HH 333° | 4.68e-12 | VV 37° | 0 / 100 / 0 | 100 | 0 | 0 |
| [cf250coatHigh-w-qr](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 6.48e-14 | 9.45e-13 | HH 5° | 4.68e-12 | VV 37° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatHigh-t-auto](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 1.03e-14 | 1.03e-12 | HH 333° | 1.01e-12 | HH 274° | 0 / 5 / 0 | 5 | 0 | 0 |
| [cf250coatHigh-t-qr](../results/columns/cf250coatHigh-lu.csv.gz) | 1,536 | 1.03e-14 | 7.45e-13 | HH 100° | 4.91e-13 | HH 231° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatMag-s-auto](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 8.95e-14 | 2.24e-12 | HH 314° | 2.56e-12 | VV 290° | 0 / 361 / 0 | 361 | 0 | 0 |
| [cf250coatMag-w-off](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 3.79e-14 | 2.13e-13 | HH 85° | 2.17e-12 | VV 292° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatMag-w-auto](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 3.79e-14 | 5.44e-13 | HH 314° | 2.16e-12 | VV 292° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatMag-w-qr](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 3.79e-14 | 2.13e-13 | HH 85° | 2.17e-12 | VV 296° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatMag-t-auto](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 7.74e-15 | 5.21e-13 | HH 314° | 1.15e-12 | HH 315° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatMag-t-qr](../results/columns/cf250coatMag-lu.csv.gz) | 1,512 | 7.74e-15 | 1.3e-13 | HH 245° | 2.3e-13 | VV 316° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatSkew-s-auto](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 2.48e-13 | 2.45e-12 | HH 352° | 5.77e-12 | HH 259° | 0 / 361 / 0 | 361 | 0 | 0 |
| [cf250coatSkew-w-off](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 9.04e-14 | 2.13e-13 | HH 253° | 1.49e-12 | VV 299° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatSkew-w-auto](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 9.04e-14 | 1.37e-12 | HH 352° | 4.87e-12 | HH 259° | 0 / 22 / 0 | 22 | 0 | 0 |
| [cf250coatSkew-w-qr](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 9.04e-14 | 2.13e-13 | HH 253° | 1.49e-12 | VV 298° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatSkew-t-auto](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 1.75e-14 | 1.31e-12 | HH 352° | 5.01e-12 | HH 259° | 0 / 13 / 0 | 13 | 0 | 0 |
| [cf250coatSkew-t-qr](../results/columns/cf250coatSkew-lu.csv.gz) | 1,513 | 1.75e-14 | 9.37e-14 | HH 226° | 1.76e-13 | HH 338° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf250coatOffset-s-auto](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 1.42e-13 | 3.85e-12 | HH 343° | 6.59e-12 | VV 303° | 0 / 722 / 0 | 722 | 0 | 0 |
| [cf250coatOffset-w-off](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 8.87e-14 | 3.15e-13 | HH 162° | 3.07e-12 | VV 12° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf250coatOffset-w-auto](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 8.87e-14 | 2.06e-12 | HH 343° | 5e-12 | HH 201° | 0 / 189 / 0 | 189 | 0 | 0 |
| [cf250coatOffset-w-qr](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 8.88e-14 | 3.15e-13 | HH 162° | 3.07e-12 | VV 12° | 0 / 0 / 0 | 0 | 4 | 0 |
| [cf250coatOffset-t-auto](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 1.69e-14 | 1.94e-12 | HH 343° | 5.23e-12 | HH 201° | 0 / 135 / 0 | 135 | 0 | 0 |
| [cf250coatOffset-t-qr](../results/columns/cf250coatOffset-lu.csv.gz) | 2,498 | 1.69e-14 | 1.44e-13 | HH 300° | 5.73e-13 | VV 345° | 0 / 0 / 0 | 0 | 4 | 0 |
| [cf3000coatHigh-s-auto](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 1.16e-13 | 1.21e-12 | HH 270° | 3.37e-10 | HH 86° | 0 / 109 / 245 | 245 | 0 | 0 |
| [cf3000coatHigh-w-off](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 1.22e-14 | 7.44e-14 | HH 286° | 1.13e-11 | HH 110° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatHigh-w-auto](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 1.22e-14 | 7.54e-14 | HH 285° | 1.5e-11 | HH 296° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatHigh-w-qr](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 1.22e-14 | 7.44e-14 | HH 286° | 1.13e-11 | HH 110° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatHigh-t-auto](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 3.93e-15 | 6.03e-14 | HH 265° | 1.58e-11 | HH 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatHigh-t-qr](../results/columns/cf3000coatHigh-lu.csv.gz) | 1,488 | 3.93e-15 | 5.96e-14 | HH 275° | 1.36e-11 | HH 266° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatMag-s-auto](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 3.25e-14 | 2.76e-13 | HH 265° | 3.15e-12 | HH 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatMag-w-off](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 3.64e-14 | 1.49e-13 | HH 258° | 2.89e-12 | HH 7° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatMag-w-auto](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 3.64e-14 | 1.5e-13 | HH 264° | 3.06e-12 | HH 334° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatMag-w-qr](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 3.64e-14 | 1.49e-13 | HH 255° | 2.89e-12 | HH 7° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatMag-t-auto](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 4.71e-15 | 9.2e-14 | HH 359° | 2.2e-12 | HH 336° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatMag-t-qr](../results/columns/cf3000coatMag-lu.csv.gz) | 1,480 | 4.71e-15 | 8.18e-14 | HH 244° | 1.63e-12 | HH 281° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatSkew-s-auto](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 7.86e-14 | 4.3e-13 | HH 257° | 4.92e-12 | HH 145° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatSkew-w-off](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 6.2e-14 | 1.07e-13 | HH 285° | 9.33e-13 | HH 177° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatSkew-w-auto](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 6.2e-14 | 1.27e-13 | HH 319° | 1.65e-12 | HH 319° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatSkew-w-qr](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 6.2e-14 | 1.07e-13 | HH 285° | 9.33e-13 | HH 177° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatSkew-t-auto](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 3.82e-15 | 8.59e-14 | HH 319° | 1.65e-12 | HH 319° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatSkew-t-qr](../results/columns/cf3000coatSkew-lu.csv.gz) | 1,482 | 3.82e-15 | 5.52e-14 | HH 258° | 8.76e-13 | VV 156° | 0 / 0 / 0 | 0 | 2 | 0 |
| [cf3000coatOffset-s-auto](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 1.19e-13 | 5.61e-13 | HH 22° | 1.26e-11 | VV 183° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatOffset-w-off](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 1.03e-13 | 1.3e-13 | HH 27° | 1.65e-11 | HH 205° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatOffset-w-auto](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 1.03e-13 | 1.55e-13 | HH 22° | 2.06e-11 | HH 209° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatOffset-w-qr](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 1.03e-13 | 1.32e-13 | HH 25° | 1.65e-11 | HH 205° | 0 / 0 / 0 | 0 | 4 | 0 |
| [cf3000coatOffset-t-auto](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 4.94e-15 | 9.54e-14 | HH 22° | 5.36e-12 | HH 149° | 0 / 0 / 0 | 0 | 0 | 0 |
| [cf3000coatOffset-t-qr](../results/columns/cf3000coatOffset-lu.csv.gz) | 2,476 | 4.94e-15 | 7.13e-14 | HH 21° | 2.03e-12 | HH 29° | 0 / 0 / 0 | 0 | 4 | 0 |

## 30 · ordermain

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [largeP2-s-off](../results/columns/largeP2-lu.csv.gz) | 11,664 | 3.82e-13 | 9.52e-12 | HH 18° | 4.12e-11 | VV 0° | 0 / 722 / 0 | 722 | 0 | 0 |
| [largeP2-t-off](../results/columns/largeP2-lu.csv.gz) | 11,664 | 1.83e-14 | 7.51e-13 | HH 127° | 1.51e-12 | HH 270° | 0 / 0 / 0 | 0 | 0 | 0 |
| [largeP2-w-off](../results/columns/largeP2-lu.csv.gz) | 11,664 | 2.71e-13 | 1.5e-12 | HH 27° | 2.2e-11 | VV 356° | 0 / 361 / 0 | 361 | 0 | 0 |
| [largeP2-s-auto](../results/columns/largeP2-lu.csv.gz) | 11,664 | 3.82e-13 | 1.08e-11 | HH 18° | 4.12e-11 | VV 2° | 0 / 722 / 0 | 722 | 0 | 0 |
| [largeP2-t-auto](../results/columns/largeP2-lu.csv.gz) | 11,664 | 1.84e-14 | 2.44e-12 | HH 78° | 2.15e-11 | HH 215° | 0 / 290 / 0 | 290 | 0 | 0 |
| [largeP2-w-auto](../results/columns/largeP2-lu.csv.gz) | 11,664 | 2.71e-13 | 3.18e-12 | HH 78° | 2.4e-11 | HH 191° | 0 / 361 / 0 | 361 | 0 | 0 |
| [largeP2-s-qr](../results/columns/largeP2-lu.csv.gz) | 11,664 | 3.82e-13 | 9.52e-12 | HH 18° | 4.12e-11 | VV 0° | 0 / 722 / 0 | 722 | 4 | 0 |
| [largeP2-t-qr](../results/columns/largeP2-lu.csv.gz) | 11,664 | 1.83e-14 | 7.51e-13 | HH 127° | 1.51e-12 | HH 269° | 0 / 0 / 0 | 0 | 4 | 0 |
| [largeP2-w-qr](../results/columns/largeP2-lu.csv.gz) | 11,664 | 2.71e-13 | 1.5e-12 | HH 27° | 2.2e-11 | VV 356° | 0 / 361 / 0 | 361 | 4 | 0 |
| [largeP3-s-off](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.85e-13 | 3.31e-11 | HH 20° | 1.25e-10 | VV 147° | 0 / 722 / 88 | 722 | 0 | 0 |
| [largeP3-t-off](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.62e-14 | 1.53e-12 | HH 133° | 5.85e-12 | HH 149° | 0 / 361 / 0 | 361 | 0 | 0 |
| [largeP3-w-off](../results/columns/largeP3-lu.csv.gz) | 17,496 | 4.43e-13 | 3.78e-12 | HH 318° | 1.02e-10 | VV 197° | 0 / 495 / 15 | 495 | 0 | 0 |
| [largeP3-s-auto](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.85e-13 | 3.53e-11 | HH 23° | 1.25e-10 | VV 147° | 0 / 722 / 94 | 722 | 0 | 0 |
| [largeP3-t-auto](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.62e-14 | 3.8e-12 | HH 23° | 3.51e-11 | HH 237° | 0 / 361 / 0 | 361 | 0 | 0 |
| [largeP3-w-auto](../results/columns/largeP3-lu.csv.gz) | 17,496 | 4.43e-13 | 6.08e-12 | HH 23° | 1.02e-10 | VV 197° | 0 / 495 / 15 | 495 | 0 | 0 |
| [largeP3-s-qr](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.85e-13 | 3.31e-11 | HH 20° | 1.25e-10 | VV 147° | 0 / 722 / 88 | 722 | 4 | 0 |
| [largeP3-t-qr](../results/columns/largeP3-lu.csv.gz) | 17,496 | 3.62e-14 | 1.53e-12 | HH 133° | 5.85e-12 | HH 149° | 0 / 361 / 0 | 361 | 4 | 0 |
| [largeP3-w-qr](../results/columns/largeP3-lu.csv.gz) | 17,496 | 4.43e-13 | 3.78e-12 | HH 318° | 1.02e-10 | VV 197° | 0 / 495 / 15 | 495 | 4 | 0 |

## 31 · confirm

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coatSkewP3t1-s-auto](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 1.91e-13 | 6.48e-12 | HH 317° | 1.76e-11 | HH 155° | 0 / 722 / 0 | 722 | 0 | 0 |
| [coatSkewP3t1-w-off](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 1.19e-12 | 9.45e-13 | HH 155° | 6.58e-11 | VV 148° | 103 / 0 / 0 | 103 | 0 | 0 |
| [coatSkewP3t1-t-off](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 2.57e-14 | 6.24e-13 | HH 242° | 2.1e-12 | VV 275° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewP3t1-w-auto](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 1.19e-12 | 2.42e-12 | HH 317° | 6.58e-11 | VV 148° | 103 / 266 / 0 | 279 | 0 | 0 |
| [coatSkewP3t1-t-auto](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 2.57e-14 | 2.2e-12 | HH 317° | 1.29e-11 | HH 316° | 0 / 76 / 0 | 76 | 0 | 0 |
| [coatSkewP3t1-w-qr](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 1.19e-12 | 9.45e-13 | HH 155° | 6.58e-11 | VV 148° | 103 / 0 / 0 | 103 | 4 | 0 |
| [coatSkewP3t1-t-qr](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 2.57e-14 | 6.24e-13 | HH 242° | 2.1e-12 | VV 275° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighP3t1-s-auto](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 1.72e-13 | 2.38e-11 | HH 157° | 1.54e-09 | HH 259° | 0 / 722 / 722 | 722 | 0 | 0 |
| [coatHighP3t1-w-off](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 6.58e-14 | 2.02e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 149 | 510 | 0 | 0 |
| [coatHighP3t1-t-off](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 2.9e-14 | 1.8e-12 | HH 259° | 1.8e-10 | VV 181° | 0 / 361 / 275 | 500 | 0 | 0 |
| [coatHighP3t1-w-auto](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 6.58e-14 | 2.07e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 174 | 510 | 0 | 0 |
| [coatHighP3t1-t-auto](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 2.9e-14 | 1.84e-12 | HH 253° | 1.8e-10 | VV 181° | 0 / 361 / 277 | 501 | 0 | 0 |
| [coatHighP3t1-w-qr](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 6.58e-14 | 2.02e-12 | HH 91° | 2.29e-10 | VV 271° | 0 / 361 / 149 | 510 | 4 | 0 |
| [coatHighP3t1-t-qr](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 2.9e-14 | 1.8e-12 | HH 259° | 1.8e-10 | VV 181° | 0 / 361 / 275 | 500 | 4 | 0 |

## 33 · coarsen

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [coatSkewN24P3-w-off](../results/columns/coatSkewN24P3-lu.csv.gz) | 978 | 6.23e-16 | 1.89e-15 | HH 312° | 2.01e-14 | VV 345° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN24P3-w-auto](../results/columns/coatSkewN24P3-lu.csv.gz) | 978 | 7.78e-16 | 8.56e-14 | HH 328° | 1.36e-12 | HH 276° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN24P3-w-qr](../results/columns/coatSkewN24P3-lu.csv.gz) | 978 | 7.78e-16 | 8.56e-14 | HH 328° | 1.36e-12 | HH 276° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN24P3-t-qr](../results/columns/coatSkewN24P3-lu.csv.gz) | 978 | 7.78e-16 | 8.56e-14 | HH 328° | 1.36e-12 | HH 276° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN24P3-w-off](../results/columns/coatHighN24P3-lu.csv.gz) | 1,008 | 1.08e-16 | 9.22e-15 | HH 85° | 1.92e-12 | HH 42° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN24P3-w-auto](../results/columns/coatHighN24P3-lu.csv.gz) | 1,008 | 1.09e-16 | 1.72e-14 | HH 294° | 8.54e-12 | HH 294° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN24P3-w-qr](../results/columns/coatHighN24P3-lu.csv.gz) | 1,008 | 1.09e-16 | 1.72e-14 | HH 294° | 8.54e-12 | HH 294° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN24P3-t-qr](../results/columns/coatHighN24P3-lu.csv.gz) | 1,008 | 1.09e-16 | 1.72e-14 | HH 294° | 8.54e-12 | HH 294° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN32P3-w-off](../results/columns/coatSkewN32P3-lu.csv.gz) | 1,269 | 1.45e-13 | 3.48e-13 | HH 5° | 7.01e-13 | HH 348° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN32P3-w-auto](../results/columns/coatSkewN32P3-lu.csv.gz) | 1,269 | 1.45e-13 | 3.86e-13 | HH 338° | 7.3e-13 | HH 360° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN32P3-w-qr](../results/columns/coatSkewN32P3-lu.csv.gz) | 1,269 | 1.45e-13 | 3.48e-13 | HH 5° | 7.14e-13 | HH 346° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkewN32P3-t-qr](../results/columns/coatSkewN32P3-lu.csv.gz) | 1,269 | 1.2e-14 | 1.49e-13 | HH 11° | 2.89e-13 | HH 308° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN32P3-w-off](../results/columns/coatHighN32P3-lu.csv.gz) | 1,296 | 2.51e-14 | 2.55e-13 | HH 65° | 1.66e-11 | HH 302° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN32P3-w-auto](../results/columns/coatHighN32P3-lu.csv.gz) | 1,296 | 2.51e-14 | 2.55e-13 | HH 65° | 1.67e-11 | HH 304° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN32P3-w-qr](../results/columns/coatHighN32P3-lu.csv.gz) | 1,296 | 2.51e-14 | 2.55e-13 | HH 65° | 1.66e-11 | HH 301° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN32P3-t-qr](../results/columns/coatHighN32P3-lu.csv.gz) | 1,296 | 7.07e-15 | 3.18e-13 | HH 268° | 2.1e-11 | HH 268° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatSkewN40P3-w-off](../results/columns/coatSkewN40P3-lu.csv.gz) | 1,566 | 1.32e-13 | 4.45e-13 | HH 342° | 5.89e-12 | VV 4° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN40P3-w-auto](../results/columns/coatSkewN40P3-lu.csv.gz) | 1,566 | 1.32e-13 | 7.05e-13 | HH 346° | 5.91e-12 | VV 4° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN40P3-w-qr](../results/columns/coatSkewN40P3-lu.csv.gz) | 1,566 | 1.32e-13 | 4.45e-13 | HH 342° | 5.91e-12 | VV 4° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN40P3-t-qr](../results/columns/coatSkewN40P3-lu.csv.gz) | 1,566 | 1.65e-14 | 3.8e-13 | HH 325° | 1.51e-12 | HH 138° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN40P3-w-off](../results/columns/coatHighN40P3-lu.csv.gz) | 1,584 | 4.51e-14 | 5.92e-13 | HH 160° | 5.27e-11 | HH 226° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN40P3-w-auto](../results/columns/coatHighN40P3-lu.csv.gz) | 1,584 | 4.51e-14 | 5.94e-13 | HH 157° | 5.07e-11 | HH 234° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN40P3-w-qr](../results/columns/coatHighN40P3-lu.csv.gz) | 1,584 | 4.51e-14 | 5.92e-13 | HH 160° | 5.28e-11 | HH 225° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN40P3-t-qr](../results/columns/coatHighN40P3-lu.csv.gz) | 1,584 | 1.55e-14 | 7.79e-13 | HH 259° | 5.34e-11 | HH 308° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN48P3-w-off](../results/columns/coatSkewN48P3-lu.csv.gz) | 1,857 | 1.52e-13 | 5.17e-13 | HH 332° | 2.58e-12 | HH 167° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN48P3-w-auto](../results/columns/coatSkewN48P3-lu.csv.gz) | 1,857 | 1.52e-13 | 9.74e-13 | HH 317° | 2.7e-12 | HH 221° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN48P3-w-qr](../results/columns/coatSkewN48P3-lu.csv.gz) | 1,857 | 1.52e-13 | 5.17e-13 | HH 332° | 2.57e-12 | HH 169° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN48P3-t-qr](../results/columns/coatSkewN48P3-lu.csv.gz) | 1,857 | 1.44e-14 | 4.45e-13 | HH 318° | 1.45e-12 | HH 350° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN48P3-w-off](../results/columns/coatHighN48P3-lu.csv.gz) | 1,872 | 4.47e-14 | 7.54e-13 | HH 244° | 6.6e-11 | HH 38° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN48P3-w-auto](../results/columns/coatHighN48P3-lu.csv.gz) | 1,872 | 4.47e-14 | 7.59e-13 | HH 251° | 6.54e-11 | HH 45° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN48P3-w-qr](../results/columns/coatHighN48P3-lu.csv.gz) | 1,872 | 4.47e-14 | 7.54e-13 | HH 244° | 6.6e-11 | HH 37° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN48P3-t-qr](../results/columns/coatHighN48P3-lu.csv.gz) | 1,872 | 2.31e-14 | 9.2e-13 | HH 262° | 5.34e-11 | HH 132° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN56P3-w-off](../results/columns/coatSkewN56P3-lu.csv.gz) | 2,160 | 1.38e-13 | 6.17e-13 | HH 214° | 2.61e-12 | HH 140° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN56P3-w-auto](../results/columns/coatSkewN56P3-lu.csv.gz) | 2,160 | 1.38e-13 | 8.56e-13 | HH 174° | 4.82e-12 | HH 157° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN56P3-w-qr](../results/columns/coatSkewN56P3-lu.csv.gz) | 2,160 | 1.38e-13 | 6.17e-13 | HH 214° | 2.61e-12 | HH 140° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN56P3-t-qr](../results/columns/coatSkewN56P3-lu.csv.gz) | 2,160 | 2.36e-14 | 4.82e-13 | HH 320° | 1.96e-12 | HH 143° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN56P3-w-off](../results/columns/coatHighN56P3-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 0 | 0 |
| [coatHighN56P3-w-auto](../results/columns/coatHighN56P3-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 45 | 45 | 0 | 0 |
| [coatHighN56P3-w-qr](../results/columns/coatHighN56P3-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 4 | 0 |
| [coatHighN56P3-t-qr](../results/columns/coatHighN56P3-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 4 | 0 |
| [coatSkewN64P3-w-off](../results/columns/coatSkewN64P3-lu.csv.gz) | 2,454 | 3.47e-13 | 5.19e-13 | HH 221° | 1.37e-11 | VV 234° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN64P3-w-auto](../results/columns/coatSkewN64P3-lu.csv.gz) | 2,454 | 3.47e-13 | 8.4e-13 | HH 170° | 1.45e-11 | HH 171° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN64P3-w-qr](../results/columns/coatSkewN64P3-lu.csv.gz) | 2,454 | 3.47e-13 | 5.19e-13 | HH 221° | 1.37e-11 | VV 234° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN64P3-t-qr](../results/columns/coatSkewN64P3-lu.csv.gz) | 2,454 | 1.45e-14 | 3.93e-13 | HH 321° | 1.77e-12 | HH 333° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN64P3-w-off](../results/columns/coatHighN64P3-lu.csv.gz) | 2,472 | 5.77e-14 | 9.46e-13 | HH 64° | 1.41e-10 | HH 244° | 0 / 0 / 73 | 73 | 0 | 0 |
| [coatHighN64P3-w-auto](../results/columns/coatHighN64P3-lu.csv.gz) | 2,472 | 5.77e-14 | 9.47e-13 | HH 346° | 1.46e-10 | HH 247° | 0 / 0 / 73 | 73 | 0 | 0 |
| [coatHighN64P3-w-qr](../results/columns/coatHighN64P3-lu.csv.gz) | 2,472 | 5.77e-14 | 9.46e-13 | HH 64° | 1.41e-10 | HH 245° | 0 / 0 / 73 | 73 | 4 | 0 |
| [coatHighN64P3-t-qr](../results/columns/coatHighN64P3-lu.csv.gz) | 2,472 | 9.37e-15 | 1.11e-12 | HH 254° | 1.17e-10 | HH 8° | 0 / 323 / 39 | 323 | 4 | 0 |
| [coatSkewN72P3-w-off](../results/columns/coatSkewN72P3-lu.csv.gz) | 2,748 | 2.39e-13 | 4.9e-13 | HH 347° | 1.09e-11 | VV 126° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN72P3-w-auto](../results/columns/coatSkewN72P3-lu.csv.gz) | 2,748 | 2.39e-13 | 8.37e-13 | HH 316° | 1.09e-11 | VV 126° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN72P3-w-qr](../results/columns/coatSkewN72P3-lu.csv.gz) | 2,748 | 2.39e-13 | 4.9e-13 | HH 347° | 1.09e-11 | VV 126° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN72P3-t-qr](../results/columns/coatSkewN72P3-lu.csv.gz) | 2,748 | 2.58e-14 | 3.28e-13 | HH 219° | 1.33e-12 | HH 358° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN72P3-w-off](../results/columns/coatHighN72P3-lu.csv.gz) | 2,760 | 6.27e-14 | 1.02e-12 | HH 230° | 9.13e-11 | HH 59° | 0 / 40 / 0 | 40 | 0 | 0 |
| [coatHighN72P3-w-auto](../results/columns/coatHighN72P3-lu.csv.gz) | 2,760 | 6.27e-14 | 1.06e-12 | HH 347° | 9.29e-11 | HH 62° | 0 / 96 / 0 | 96 | 0 | 0 |
| [coatHighN72P3-w-qr](../results/columns/coatHighN72P3-lu.csv.gz) | 2,760 | 6.27e-14 | 1.02e-12 | HH 230° | 9.14e-11 | HH 59° | 0 / 40 / 0 | 40 | 4 | 0 |
| [coatHighN72P3-t-qr](../results/columns/coatHighN72P3-lu.csv.gz) | 2,760 | 8.46e-15 | 1.07e-12 | HH 146° | 1.13e-10 | HH 184° | 0 / 278 / 91 | 293 | 4 | 0 |
| [coatSkewN80P3-w-off](../results/columns/coatSkewN80P3-lu.csv.gz) | 3,042 | 2.75e-13 | 5e-13 | HH 227° | 7.46e-12 | VV 287° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN80P3-w-auto](../results/columns/coatSkewN80P3-lu.csv.gz) | 3,042 | 2.75e-13 | 1.05e-12 | HH 253° | 7.43e-12 | VV 287° | 0 / 1 / 0 | 1 | 0 | 0 |
| [coatSkewN80P3-w-qr](../results/columns/coatSkewN80P3-lu.csv.gz) | 3,042 | 2.75e-13 | 5e-13 | HH 227° | 7.42e-12 | VV 287° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN80P3-t-qr](../results/columns/coatSkewN80P3-lu.csv.gz) | 3,042 | 1.33e-14 | 4.91e-13 | HH 24° | 2.12e-12 | HH 331° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN80P3-w-off](../results/columns/coatHighN80P3-lu.csv.gz) | 3,048 | 4.22e-14 | 1.61e-12 | HH 90° | 1.52e-10 | HH 224° | 0 / 361 / 262 | 361 | 0 | 0 |
| [coatHighN80P3-w-auto](../results/columns/coatHighN80P3-lu.csv.gz) | 3,048 | 4.22e-14 | 1.61e-12 | HH 87° | 1.52e-10 | HH 232° | 0 / 361 / 259 | 361 | 0 | 0 |
| [coatHighN80P3-w-qr](../results/columns/coatHighN80P3-lu.csv.gz) | 3,048 | 4.22e-14 | 1.61e-12 | HH 90° | 1.52e-10 | HH 224° | 0 / 361 / 262 | 361 | 4 | 0 |
| [coatHighN80P3-t-qr](../results/columns/coatHighN80P3-lu.csv.gz) | 3,048 | 6.81e-14 | 1.11e-12 | HH 273° | 3.03e-10 | VV 102° | 0 / 240 / 372 | 604 | 4 | 0 |
| [coatSkewN88P3-w-off](../results/columns/coatSkewN88P3-lu.csv.gz) | 3,336 | 1.59e-13 | 5.65e-13 | HH 19° | 5.91e-12 | VV 170° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN88P3-w-auto](../results/columns/coatSkewN88P3-lu.csv.gz) | 3,336 | 1.59e-13 | 9.37e-13 | HH 2° | 5.91e-12 | VV 170° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN88P3-w-qr](../results/columns/coatSkewN88P3-lu.csv.gz) | 3,336 | 1.59e-13 | 5.65e-13 | HH 19° | 5.91e-12 | VV 170° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN88P3-t-qr](../results/columns/coatSkewN88P3-lu.csv.gz) | 3,336 | 4.66e-14 | 5.31e-13 | HH 29° | 1.98e-12 | HH 329° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN88P3-w-off](../results/columns/coatHighN88P3-lu.csv.gz) | 3,384 | 4.37e-14 | 1.72e-12 | HH 147° | 1.93e-10 | HH 56° | 0 / 361 / 246 | 426 | 0 | 0 |
| [coatHighN88P3-w-auto](../results/columns/coatHighN88P3-lu.csv.gz) | 3,384 | 4.37e-14 | 1.74e-12 | HH 155° | 1.91e-10 | HH 54° | 0 / 361 / 233 | 426 | 0 | 0 |
| [coatHighN88P3-w-qr](../results/columns/coatHighN88P3-lu.csv.gz) | 3,384 | 4.37e-14 | 1.72e-12 | HH 147° | 1.93e-10 | HH 56° | 0 / 361 / 245 | 425 | 4 | 0 |
| [coatHighN88P3-t-qr](../results/columns/coatHighN88P3-lu.csv.gz) | 3,384 | 2.74e-14 | 1.5e-12 | HH 79° | 1.58e-10 | HH 194° | 0 / 361 / 299 | 566 | 4 | 0 |
| [coatSkewN96P3-w-off](../results/columns/coatSkewN96P3-lu.csv.gz) | 3,624 | 2.82e-13 | 6.84e-13 | HH 325° | 3.55e-12 | VV 225° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN96P3-w-auto](../results/columns/coatSkewN96P3-lu.csv.gz) | 3,624 | 2.82e-13 | 1.75e-12 | HH 346° | 7.08e-12 | HH 151° | 0 / 26 / 0 | 26 | 0 | 0 |
| [coatSkewN96P3-w-qr](../results/columns/coatSkewN96P3-lu.csv.gz) | 3,624 | 2.82e-13 | 6.84e-13 | HH 325° | 3.55e-12 | VV 225° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN96P3-t-qr](../results/columns/coatSkewN96P3-lu.csv.gz) | 3,624 | 2.51e-14 | 5.46e-13 | HH 29° | 2.13e-12 | HH 144° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN96P3-w-off](../results/columns/coatHighN96P3-lu.csv.gz) | 3,672 | 6.09e-14 | 1.94e-12 | HH 279° | 9.74e-11 | HH 102° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatHighN96P3-w-auto](../results/columns/coatHighN96P3-lu.csv.gz) | 3,672 | 6.09e-14 | 2.02e-12 | HH 271° | 1.08e-10 | HH 270° | 0 / 361 / 10 | 361 | 0 | 0 |
| [coatHighN96P3-w-qr](../results/columns/coatHighN96P3-lu.csv.gz) | 3,672 | 6.09e-14 | 1.94e-12 | HH 279° | 9.74e-11 | HH 102° | 0 / 361 / 0 | 361 | 4 | 0 |
| [coatHighN96P3-t-qr](../results/columns/coatHighN96P3-lu.csv.gz) | 3,672 | 1.07e-14 | 1.38e-12 | HH 247° | 1.42e-10 | HH 13° | 0 / 361 / 119 | 361 | 4 | 0 |
| [coatSkewN104P3-w-off](../results/columns/coatSkewN104P3-lu.csv.gz) | 3,915 | 1.78e-13 | 7.46e-13 | HH 327° | 9.19e-12 | VV 359° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN104P3-w-auto](../results/columns/coatSkewN104P3-lu.csv.gz) | 3,915 | 1.78e-13 | 1.98e-12 | HH 346° | 9.19e-12 | VV 359° | 0 / 32 / 0 | 32 | 0 | 0 |
| [coatSkewN104P3-w-qr](../results/columns/coatSkewN104P3-lu.csv.gz) | 3,915 | 1.78e-13 | 7.46e-13 | HH 327° | 9.19e-12 | VV 359° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN104P3-t-qr](../results/columns/coatSkewN104P3-lu.csv.gz) | 3,915 | 2.23e-14 | 5.8e-13 | HH 26° | 2.03e-12 | HH 329° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN104P3-w-off](../results/columns/coatHighN104P3-lu.csv.gz) | 3,960 | 1.66e-13 | 2.2e-12 | HH 101° | 6.96e-10 | HH 187° | 0 / 361 / 407 | 530 | 0 | 0 |
| [coatHighN104P3-w-auto](../results/columns/coatHighN104P3-lu.csv.gz) | 3,960 | 1.66e-13 | 2.22e-12 | HH 99° | 6.9e-10 | HH 186° | 0 / 361 / 408 | 530 | 0 | 0 |
| [coatHighN104P3-w-qr](../results/columns/coatHighN104P3-lu.csv.gz) | 3,960 | 1.66e-13 | 2.2e-12 | HH 101° | 6.96e-10 | HH 187° | 0 / 361 / 407 | 530 | 4 | 0 |
| [coatHighN104P3-t-qr](../results/columns/coatHighN104P3-lu.csv.gz) | 3,960 | 1.81e-14 | 1.77e-12 | HH 72° | 1.57e-10 | HH 16° | 0 / 361 / 112 | 361 | 4 | 0 |
| [coatSkewN112P3-w-off](../results/columns/coatSkewN112P3-lu.csv.gz) | 4,209 | 1.88e-13 | 7.45e-13 | HH 160° | 7.44e-12 | VV 310° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN112P3-w-auto](../results/columns/coatSkewN112P3-lu.csv.gz) | 4,209 | 1.88e-13 | 1.43e-12 | HH 172° | 1.43e-11 | HH 172° | 0 / 126 / 0 | 126 | 0 | 0 |
| [coatSkewN112P3-w-qr](../results/columns/coatSkewN112P3-lu.csv.gz) | 4,209 | 1.88e-13 | 7.45e-13 | HH 160° | 7.44e-12 | VV 310° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN112P3-t-qr](../results/columns/coatSkewN112P3-lu.csv.gz) | 4,209 | 1.88e-14 | 5.84e-13 | HH 224° | 1.31e-12 | HH 173° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN112P3-w-off](../results/columns/coatHighN112P3-lu.csv.gz) | 4,248 | 4.72e-14 | 2.09e-12 | HH 95° | 1.78e-10 | VV 1° | 0 / 361 / 94 | 436 | 0 | 0 |
| [coatHighN112P3-w-auto](../results/columns/coatHighN112P3-lu.csv.gz) | 4,248 | 4.72e-14 | 2.11e-12 | HH 90° | 1.78e-10 | VV 1° | 0 / 361 / 100 | 436 | 0 | 0 |
| [coatHighN112P3-w-qr](../results/columns/coatHighN112P3-lu.csv.gz) | 4,248 | 4.72e-14 | 2.09e-12 | HH 95° | 1.78e-10 | VV 1° | 0 / 361 / 94 | 436 | 4 | 0 |
| [coatHighN112P3-t-qr](../results/columns/coatHighN112P3-lu.csv.gz) | 4,248 | 1.07e-14 | 1.83e-12 | HH 254° | 1.7e-10 | HH 9° | 0 / 361 / 119 | 361 | 4 | 0 |
| [coatSkewN116P3-w-off](../results/columns/coatSkewN116P3-lu.csv.gz) | 4,356 | 1.89e-13 | 8.17e-13 | HH 165° | 7.73e-12 | HH 143° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN116P3-w-auto](../results/columns/coatSkewN116P3-lu.csv.gz) | 4,356 | 1.89e-13 | 1.76e-12 | HH 346° | 9.95e-12 | HH 243° | 0 / 237 / 0 | 237 | 0 | 0 |
| [coatSkewN116P3-w-qr](../results/columns/coatSkewN116P3-lu.csv.gz) | 4,356 | 1.89e-13 | 8.17e-13 | HH 165° | 7.73e-12 | HH 143° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN116P3-t-qr](../results/columns/coatSkewN116P3-lu.csv.gz) | 4,356 | 1.77e-14 | 6.9e-13 | HH 230° | 1.81e-12 | HH 202° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN116P3-w-off](../results/columns/coatHighN116P3-lu.csv.gz) | 4,392 | 6.48e-14 | 1.94e-12 | HH 93° | 9.86e-11 | HH 236° | 0 / 361 / 0 | 361 | 0 | 0 |
| [coatHighN116P3-w-auto](../results/columns/coatHighN116P3-lu.csv.gz) | 4,392 | 6.48e-14 | 1.98e-12 | HH 86° | 1.18e-10 | HH 248° | 0 / 361 / 15 | 361 | 0 | 0 |
| [coatHighN116P3-w-qr](../results/columns/coatHighN116P3-lu.csv.gz) | 4,392 | 6.48e-14 | 1.94e-12 | HH 93° | 9.86e-11 | HH 236° | 0 / 361 / 0 | 361 | 4 | 0 |
| [coatHighN116P3-t-qr](../results/columns/coatHighN116P3-lu.csv.gz) | 4,392 | 2.63e-14 | 1.77e-12 | HH 253° | 1.46e-10 | HH 189° | 0 / 361 / 104 | 361 | 4 | 0 |
| [coatSkewN119P3-w-off](../results/columns/coatSkewN119P3-lu.csv.gz) | 4,464 | 4.39e-13 | 8.15e-13 | HH 165° | 8.84e-12 | VV 275° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatSkewN119P3-w-auto](../results/columns/coatSkewN119P3-lu.csv.gz) | 4,464 | 4.39e-13 | 2.17e-12 | HH 270° | 1.65e-11 | HH 270° | 0 / 261 / 0 | 261 | 0 | 0 |
| [coatSkewN119P3-w-qr](../results/columns/coatSkewN119P3-lu.csv.gz) | 4,464 | 4.39e-13 | 8.15e-13 | HH 165° | 8.84e-12 | VV 275° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatSkewN119P3-t-qr](../results/columns/coatSkewN119P3-lu.csv.gz) | 4,464 | 4.86e-14 | 5.83e-13 | HH 232° | 1.18e-12 | HH 181° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN119P3-w-off](../results/columns/coatHighN119P3-lu.csv.gz) | 4,500 | 6.75e-14 | 1.94e-12 | HH 245° | 1.09e-10 | VV 213° | 0 / 361 / 22 | 383 | 0 | 0 |
| [coatHighN119P3-w-auto](../results/columns/coatHighN119P3-lu.csv.gz) | 4,500 | 6.75e-14 | 1.95e-12 | HH 253° | 1.09e-10 | VV 213° | 0 / 361 / 22 | 383 | 0 | 0 |
| [coatHighN119P3-w-qr](../results/columns/coatHighN119P3-lu.csv.gz) | 4,500 | 6.75e-14 | 1.94e-12 | HH 245° | 1.09e-10 | VV 213° | 0 / 361 / 22 | 383 | 4 | 0 |
| [coatHighN119P3-t-qr](../results/columns/coatHighN119P3-lu.csv.gz) | 4,500 | 1.57e-14 | 1.6e-12 | HH 43° | 1.29e-10 | HH 60° | 0 / 361 / 56 | 361 | 4 | 0 |

## 34 · field

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [field1250t4-w-off](../results/columns/field1250t4-lu.csv.gz) | 1,888 | 5.19e-14 | 5.49e-13 | HH 307° | 3.39e-11 | HH 250° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1250t4-w-qr](../results/columns/field1250t4-lu.csv.gz) | 1,888 | 5.19e-14 | 5.49e-13 | HH 307° | 3.39e-11 | HH 250° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1250t4-t-qr](../results/columns/field1250t4-lu.csv.gz) | 1,888 | 1.22e-14 | 5.92e-13 | HH 308° | 5.55e-11 | HH 277° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1300t4-w-off](../results/columns/field1300t4-lu.csv.gz) | 1,886 | 5e-14 | 4.71e-13 | HH 293° | 3.45e-11 | VV 268° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1300t4-w-qr](../results/columns/field1300t4-lu.csv.gz) | 1,886 | 5e-14 | 4.71e-13 | HH 293° | 3.45e-11 | VV 268° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1300t4-t-qr](../results/columns/field1300t4-lu.csv.gz) | 1,886 | 1.48e-14 | 6.74e-13 | HH 309° | 5.72e-11 | HH 12° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1340t4-w-off](../results/columns/field1340t4-lu.csv.gz) | 1,886 | 7.3e-14 | 4.88e-13 | HH 320° | 1.6e-10 | VV 298° | 0 / 0 / 41 | 41 | 0 | 0 |
| [field1340t4-w-qr](../results/columns/field1340t4-lu.csv.gz) | 1,886 | 7.3e-14 | 4.88e-13 | HH 320° | 1.6e-10 | VV 298° | 0 / 0 / 41 | 41 | 4 | 0 |
| [field1340t4-t-qr](../results/columns/field1340t4-lu.csv.gz) | 1,886 | 8.86e-15 | 7.47e-13 | HH 314° | 5.91e-11 | VV 269° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1349t4-w-off](../results/columns/field1349t4-lu.csv.gz) | 1,886 | 6.11e-14 | 5e-13 | HH 323° | 8.04e-11 | VV 299° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1349t4-w-qr](../results/columns/field1349t4-lu.csv.gz) | 1,886 | 6.11e-14 | 5e-13 | HH 323° | 8.04e-11 | VV 299° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1349t4-t-qr](../results/columns/field1349t4-lu.csv.gz) | 1,886 | 1.48e-14 | 7.55e-13 | HH 314° | 5.13e-11 | HH 54° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1350t1-s-off](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 8.47e-14 | 7.88e-12 | HH 260° | 6.23e-10 | HH 344° | 0 / 722 / 404 | 722 | 0 | 0 |
| [field1350t1-t-off](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.37e-15 | 7.6e-13 | HH 313° | 5.3e-11 | HH 52° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1350t1-w-off](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.12e-14 | 4.99e-13 | HH 323° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 0 | 0 |
| [field1350t1-s-auto](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 8.47e-14 | 7.88e-12 | HH 261° | 6.24e-10 | HH 344° | 0 / 722 / 404 | 722 | 0 | 0 |
| [field1350t1-t-auto](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.37e-15 | 7.6e-13 | HH 312° | 5.32e-11 | HH 53° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1350t1-w-auto](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.12e-14 | 5e-13 | HH 328° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 0 | 0 |
| [field1350t1-s-qr](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 8.47e-14 | 7.88e-12 | HH 260° | 6.23e-10 | HH 344° | 0 / 722 / 404 | 722 | 4 | 0 |
| [field1350t1-t-qr](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.37e-15 | 7.6e-13 | HH 313° | 5.3e-11 | HH 52° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1350t1-w-qr](../results/columns/field1350t1-lu.csv.gz) | 1,886 | 9.12e-14 | 4.99e-13 | HH 323° | 1.25e-10 | VV 255° | 0 / 0 / 123 | 123 | 4 | 0 |
| [field1351t4-w-off](../results/columns/field1351t4-lu.csv.gz) | 1,886 | 9.65e-14 | 5e-13 | HH 324° | 9.94e-11 | VV 242° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1351t4-w-qr](../results/columns/field1351t4-lu.csv.gz) | 1,886 | 9.65e-14 | 5e-13 | HH 324° | 9.94e-11 | VV 242° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1351t4-t-qr](../results/columns/field1351t4-lu.csv.gz) | 1,886 | 9.42e-15 | 7.56e-13 | HH 314° | 5.13e-11 | HH 54° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1360t4-w-off](../results/columns/field1360t4-lu.csv.gz) | 1,886 | 4.03e-14 | 4.81e-13 | HH 324° | 4.26e-11 | HH 355° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1360t4-w-qr](../results/columns/field1360t4-lu.csv.gz) | 1,886 | 4.03e-14 | 4.81e-13 | HH 324° | 4.26e-11 | HH 354° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1360t4-t-qr](../results/columns/field1360t4-lu.csv.gz) | 1,886 | 9.93e-15 | 7.6e-13 | HH 313° | 5.29e-11 | HH 54° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1400t4-w-off](../results/columns/field1400t4-lu.csv.gz) | 1,884 | 5.93e-14 | 5.88e-13 | HH 323° | 5.02e-11 | HH 321° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1400t4-w-qr](../results/columns/field1400t4-lu.csv.gz) | 1,884 | 5.93e-14 | 5.88e-13 | HH 323° | 5.02e-11 | HH 320° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1400t4-t-qr](../results/columns/field1400t4-lu.csv.gz) | 1,884 | 8.74e-15 | 7.18e-13 | HH 315° | 7.24e-11 | HH 355° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1450t4-w-off](../results/columns/field1450t4-lu.csv.gz) | 1,884 | 6.68e-14 | 5.99e-13 | HH 343° | 6.17e-11 | HH 38° | 0 / 0 / 0 | 0 | 0 | 0 |
| [field1450t4-w-qr](../results/columns/field1450t4-lu.csv.gz) | 1,884 | 6.68e-14 | 5.99e-13 | HH 343° | 6.17e-11 | HH 38° | 0 / 0 / 0 | 0 | 4 | 0 |
| [field1450t4-t-qr](../results/columns/field1450t4-lu.csv.gz) | 1,884 | 2.57e-14 | 8.15e-13 | HH 343° | 8.34e-11 | HH 49° | 0 / 0 / 0 | 0 | 4 | 0 |

## 36 · neighbors

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [near639t4-w-off](../results/columns/near639t4-lu.csv.gz) | 7,740 | 2.97e-13 | 8.77e-13 | HH 32° | 1.32e-11 | HH 189° | 0 / 0 / 0 | 0 | 0 | 0 |
| [near639t4-w-qr](../results/columns/near639t4-lu.csv.gz) | 7,740 | 2.97e-13 | 8.77e-13 | HH 32° | 1.32e-11 | HH 189° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near639t4-t-qr](../results/columns/near639t4-lu.csv.gz) | 7,740 | 2.61e-14 | 4.21e-13 | HH 220° | 1.1e-12 | VV 360° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near641t4-w-off](../results/columns/near641t4-lu.csv.gz) | 7,764 | 5.99e-13 | 8.91e-13 | HH 210° | 1.54e-11 | HH 198° | 0 / 0 / 0 | 0 | 0 | 0 |
| [near641t4-w-qr](../results/columns/near641t4-lu.csv.gz) | 7,764 | 5.99e-13 | 8.91e-13 | HH 210° | 1.54e-11 | HH 198° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near641t4-t-qr](../results/columns/near641t4-lu.csv.gz) | 7,764 | 2.67e-14 | 2.84e-13 | HH 32° | 1.78e-12 | VV 146° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near640t1-w-off](../results/columns/near640t1-lu.csv.gz) | 7,752 | 3.34e-13 | 1e-12 | HH 130° | 2e-11 | VV 295° | 0 / 21 / 0 | 21 | 0 | 0 |
| [near640t1-w-qr](../results/columns/near640t1-lu.csv.gz) | 7,752 | 3.34e-13 | 1e-12 | HH 130° | 2e-11 | VV 295° | 0 / 21 / 0 | 21 | 4 | 0 |
| [near640t1-t-qr](../results/columns/near640t1-lu.csv.gz) | 7,752 | 2.36e-14 | 4.01e-13 | HH 142° | 1.59e-12 | VV 359° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near620t4-w-off](../results/columns/near620t4-lu.csv.gz) | 7,512 | 2.55e-13 | 1.03e-12 | HH 124° | 1.11e-11 | VV 141° | 0 / 46 / 0 | 46 | 0 | 0 |
| [near620t4-w-qr](../results/columns/near620t4-lu.csv.gz) | 7,512 | 2.55e-13 | 1.03e-12 | HH 124° | 1.11e-11 | VV 141° | 0 / 46 / 0 | 46 | 4 | 0 |
| [near620t4-t-qr](../results/columns/near620t4-lu.csv.gz) | 7,512 | 3.33e-14 | 4.03e-13 | HH 138° | 1.46e-12 | VV 241° | 0 / 0 / 0 | 0 | 4 | 0 |
| [near660t4-w-off](../results/columns/near660t4-lu.csv.gz) | 7,992 | 5.79e-13 | 1.03e-12 | HH 131° | 1.43e-11 | VV 41° | 0 / 90 / 0 | 90 | 0 | 0 |
| [near660t4-w-qr](../results/columns/near660t4-lu.csv.gz) | 7,992 | 5.79e-13 | 1.03e-12 | HH 131° | 1.43e-11 | VV 41° | 0 / 90 / 0 | 90 | 4 | 0 |
| [near660t4-t-qr](../results/columns/near660t4-lu.csv.gz) | 7,992 | 4.52e-14 | 4.17e-13 | HH 226° | 2.36e-12 | VV 35° | 0 / 0 / 0 | 0 | 4 | 0 |

## 39 · fine

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [again56t1-w-off](../results/columns/again56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 48 | 48 | 0 | 0 |
| [again56t1-w-auto](../results/columns/again56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 46 | 46 | 0 | 0 |
| [again56t1-w-idle](../results/columns/again56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 46 | 46 | 0 | 0 |
| [again56t1-w-qr](../results/columns/again56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 48 | 48 | 4 | 0 |
| [again56t1-t-off](../results/columns/again56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 0 | 0 |
| [again56t1-t-auto](../results/columns/again56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 1.01e-12 | HH 253° | 1.1e-10 | HH 184° | 0 / 2 / 17 | 19 | 0 | 0 |
| [again56t1-t-qr](../results/columns/again56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 4 | 0 |
| [again56t4-w-off](../results/columns/again56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 0 | 0 |
| [again56t4-w-auto](../results/columns/again56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 45 | 45 | 0 | 0 |
| [again56t4-w-idle](../results/columns/again56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 45 | 45 | 0 | 0 |
| [again56t4-w-qr](../results/columns/again56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 4 | 0 |
| [again56t4-t-off](../results/columns/again56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 0 | 0 |
| [again56t4-t-auto](../results/columns/again56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 1.01e-12 | HH 253° | 1.1e-10 | HH 184° | 0 / 2 / 17 | 19 | 0 | 0 |
| [again56t4-t-qr](../results/columns/again56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 4 | 0 |
| [coatHighN25P3-w-off](../results/columns/coatHighN25P3-lu.csv.gz) | 1,044 | 2.37e-14 | 3.29e-13 | HH 260° | 2.37e-11 | HH 193° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN25P3-w-auto](../results/columns/coatHighN25P3-lu.csv.gz) | 1,044 | 2.37e-14 | 3.36e-13 | HH 257° | 2.37e-11 | HH 193° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN25P3-w-qr](../results/columns/coatHighN25P3-lu.csv.gz) | 1,044 | 2.37e-14 | 3.29e-13 | HH 260° | 2.37e-11 | HH 193° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN25P3-t-qr](../results/columns/coatHighN25P3-lu.csv.gz) | 1,044 | 5.3e-15 | 1.9e-13 | HH 243° | 1.46e-11 | VV 90° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN26P3-w-off](../results/columns/coatHighN26P3-lu.csv.gz) | 1,080 | 2.89e-14 | 2.7e-13 | HH 8° | 1.46e-11 | HH 328° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN26P3-w-auto](../results/columns/coatHighN26P3-lu.csv.gz) | 1,080 | 2.89e-14 | 2.7e-13 | HH 8° | 1.47e-11 | HH 328° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN26P3-w-qr](../results/columns/coatHighN26P3-lu.csv.gz) | 1,080 | 2.89e-14 | 2.7e-13 | HH 8° | 1.46e-11 | HH 328° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN26P3-t-qr](../results/columns/coatHighN26P3-lu.csv.gz) | 1,080 | 8.72e-15 | 3.12e-13 | HH 86° | 1.84e-11 | HH 303° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN27P3-w-off](../results/columns/coatHighN27P3-lu.csv.gz) | 1,116 | 3.24e-14 | 3.68e-13 | HH 153° | 2.85e-11 | HH 254° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN27P3-w-auto](../results/columns/coatHighN27P3-lu.csv.gz) | 1,116 | 3.24e-14 | 3.68e-13 | HH 153° | 3.13e-11 | HH 259° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN27P3-w-qr](../results/columns/coatHighN27P3-lu.csv.gz) | 1,116 | 3.24e-14 | 3.68e-13 | HH 153° | 2.85e-11 | HH 254° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN27P3-t-qr](../results/columns/coatHighN27P3-lu.csv.gz) | 1,116 | 1e-14 | 3.21e-13 | HH 263° | 1.79e-11 | HH 234° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN28P3-w-off](../results/columns/coatHighN28P3-lu.csv.gz) | 1,152 | 2.83e-14 | 2.93e-13 | HH 316° | 1.67e-11 | HH 310° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN28P3-w-auto](../results/columns/coatHighN28P3-lu.csv.gz) | 1,152 | 2.83e-14 | 2.93e-13 | HH 310° | 1.68e-11 | HH 310° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN28P3-w-qr](../results/columns/coatHighN28P3-lu.csv.gz) | 1,152 | 2.83e-14 | 2.93e-13 | HH 315° | 1.67e-11 | HH 310° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN28P3-t-qr](../results/columns/coatHighN28P3-lu.csv.gz) | 1,152 | 1.16e-14 | 3.5e-13 | HH 286° | 2.85e-11 | HH 99° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN29P3-w-off](../results/columns/coatHighN29P3-lu.csv.gz) | 1,188 | 3.38e-14 | 3.74e-13 | HH 302° | 2.44e-11 | HH 200° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN29P3-w-auto](../results/columns/coatHighN29P3-lu.csv.gz) | 1,188 | 3.38e-14 | 3.72e-13 | HH 302° | 2.44e-11 | HH 200° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN29P3-w-qr](../results/columns/coatHighN29P3-lu.csv.gz) | 1,188 | 3.38e-14 | 3.74e-13 | HH 302° | 2.44e-11 | HH 200° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN29P3-t-qr](../results/columns/coatHighN29P3-lu.csv.gz) | 1,188 | 8.85e-15 | 3e-13 | HH 180° | 1.88e-11 | HH 138° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN30P3-w-off](../results/columns/coatHighN30P3-lu.csv.gz) | 1,224 | 2.88e-14 | 3.2e-13 | HH 23° | 2.27e-11 | HH 307° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN30P3-w-auto](../results/columns/coatHighN30P3-lu.csv.gz) | 1,224 | 2.88e-14 | 3.2e-13 | HH 23° | 2.38e-11 | HH 288° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN30P3-w-qr](../results/columns/coatHighN30P3-lu.csv.gz) | 1,224 | 2.88e-14 | 3.2e-13 | HH 23° | 2.27e-11 | HH 307° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN30P3-t-qr](../results/columns/coatHighN30P3-lu.csv.gz) | 1,224 | 7.7e-15 | 3.12e-13 | HH 270° | 1.89e-11 | HH 98° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN31P3-w-off](../results/columns/coatHighN31P3-lu.csv.gz) | 1,260 | 8.69e-14 | 3.4e-13 | HH 82° | 2.25e-11 | VV 98° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN31P3-w-auto](../results/columns/coatHighN31P3-lu.csv.gz) | 1,260 | 8.69e-14 | 3.4e-13 | HH 82° | 2.25e-11 | VV 98° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN31P3-w-qr](../results/columns/coatHighN31P3-lu.csv.gz) | 1,260 | 8.69e-14 | 3.4e-13 | HH 82° | 2.25e-11 | VV 98° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN31P3-t-qr](../results/columns/coatHighN31P3-lu.csv.gz) | 1,260 | 1.02e-14 | 3.88e-13 | HH 320° | 2.54e-11 | VV 275° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN33P3-w-off](../results/columns/coatHighN33P3-lu.csv.gz) | 1,332 | 8.34e-14 | 3.02e-13 | HH 264° | 3.63e-11 | VV 175° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN33P3-w-auto](../results/columns/coatHighN33P3-lu.csv.gz) | 1,332 | 8.34e-14 | 3.07e-13 | HH 257° | 3.63e-11 | VV 175° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN33P3-w-qr](../results/columns/coatHighN33P3-lu.csv.gz) | 1,332 | 8.34e-14 | 3.02e-13 | HH 264° | 3.63e-11 | VV 175° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN33P3-t-qr](../results/columns/coatHighN33P3-lu.csv.gz) | 1,332 | 7.26e-15 | 3.16e-13 | HH 275° | 1.31e-11 | VV 350° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN34P3-w-off](../results/columns/coatHighN34P3-lu.csv.gz) | 1,368 | 2.16e-14 | 3.55e-13 | HH 336° | 3.96e-11 | HH 27° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN34P3-w-auto](../results/columns/coatHighN34P3-lu.csv.gz) | 1,368 | 2.16e-14 | 3.56e-13 | HH 336° | 3.96e-11 | HH 27° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN34P3-w-qr](../results/columns/coatHighN34P3-lu.csv.gz) | 1,368 | 2.16e-14 | 3.55e-13 | HH 336° | 3.96e-11 | HH 27° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN34P3-t-qr](../results/columns/coatHighN34P3-lu.csv.gz) | 1,368 | 6.12e-15 | 2.79e-13 | HH 95° | 2.27e-11 | HH 95° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN35P3-w-off](../results/columns/coatHighN35P3-lu.csv.gz) | 1,404 | 7.37e-14 | 2.73e-13 | HH 263° | 1.44e-11 | HH 204° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN35P3-w-auto](../results/columns/coatHighN35P3-lu.csv.gz) | 1,404 | 7.37e-14 | 2.73e-13 | HH 263° | 1.44e-11 | HH 204° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN35P3-w-qr](../results/columns/coatHighN35P3-lu.csv.gz) | 1,404 | 7.37e-14 | 2.73e-13 | HH 263° | 1.44e-11 | HH 204° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN35P3-t-qr](../results/columns/coatHighN35P3-lu.csv.gz) | 1,404 | 8.37e-15 | 4.63e-13 | HH 320° | 2.55e-11 | HH 182° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN36P3-w-off](../results/columns/coatHighN36P3-lu.csv.gz) | 1,440 | 2.1e-14 | 3.19e-13 | HH 340° | 3.58e-11 | HH 31° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN36P3-w-auto](../results/columns/coatHighN36P3-lu.csv.gz) | 1,440 | 2.1e-14 | 3.2e-13 | HH 335° | 3.58e-11 | HH 31° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN36P3-w-qr](../results/columns/coatHighN36P3-lu.csv.gz) | 1,440 | 2.1e-14 | 3.19e-13 | HH 340° | 3.58e-11 | HH 31° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN36P3-t-qr](../results/columns/coatHighN36P3-lu.csv.gz) | 1,440 | 5.42e-15 | 3.15e-13 | HH 211° | 3.02e-11 | HH 107° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN37P3-w-off](../results/columns/coatHighN37P3-lu.csv.gz) | 1,476 | 7e-14 | 2.87e-13 | HH 264° | 1.59e-11 | HH 216° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN37P3-w-auto](../results/columns/coatHighN37P3-lu.csv.gz) | 1,476 | 7e-14 | 2.89e-13 | HH 263° | 1.59e-11 | HH 216° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN37P3-w-qr](../results/columns/coatHighN37P3-lu.csv.gz) | 1,476 | 7e-14 | 2.87e-13 | HH 264° | 1.59e-11 | HH 216° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN37P3-t-qr](../results/columns/coatHighN37P3-lu.csv.gz) | 1,476 | 8.79e-15 | 4.29e-13 | HH 136° | 2.43e-11 | HH 70° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN38P3-w-off](../results/columns/coatHighN38P3-lu.csv.gz) | 1,512 | 2.46e-14 | 3.76e-13 | HH 335° | 4.14e-11 | HH 37° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN38P3-w-auto](../results/columns/coatHighN38P3-lu.csv.gz) | 1,512 | 2.46e-14 | 3.72e-13 | HH 154° | 4.14e-11 | HH 37° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN38P3-w-qr](../results/columns/coatHighN38P3-lu.csv.gz) | 1,512 | 2.46e-14 | 3.76e-13 | HH 335° | 4.14e-11 | HH 37° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN38P3-t-qr](../results/columns/coatHighN38P3-lu.csv.gz) | 1,512 | 7.67e-15 | 3.64e-13 | HH 26° | 3.42e-11 | HH 283° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN39P3-w-off](../results/columns/coatHighN39P3-lu.csv.gz) | 1,548 | 9.28e-14 | 5.13e-13 | HH 105° | 3.39e-11 | HH 264° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN39P3-w-auto](../results/columns/coatHighN39P3-lu.csv.gz) | 1,548 | 9.28e-14 | 5.13e-13 | HH 105° | 3.31e-11 | HH 255° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN39P3-w-qr](../results/columns/coatHighN39P3-lu.csv.gz) | 1,548 | 9.28e-14 | 5.13e-13 | HH 105° | 3.39e-11 | HH 264° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN39P3-t-qr](../results/columns/coatHighN39P3-lu.csv.gz) | 1,548 | 1.24e-14 | 7.55e-13 | HH 155° | 7.05e-11 | HH 270° | 0 / 0 / 0 | 0 | 2 | 0 |
| [coatHighN41P3-w-off](../results/columns/coatHighN41P3-lu.csv.gz) | 1,620 | 9.79e-14 | 5.38e-13 | HH 105° | 4.34e-11 | HH 66° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN41P3-w-auto](../results/columns/coatHighN41P3-lu.csv.gz) | 1,620 | 9.79e-14 | 5.4e-13 | HH 107° | 4.32e-11 | HH 58° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN41P3-w-qr](../results/columns/coatHighN41P3-lu.csv.gz) | 1,620 | 9.79e-14 | 5.38e-13 | HH 105° | 4.34e-11 | HH 67° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN41P3-t-qr](../results/columns/coatHighN41P3-lu.csv.gz) | 1,620 | 1.28e-14 | 7.59e-13 | HH 329° | 5.85e-11 | HH 212° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN42P3-w-off](../results/columns/coatHighN42P3-lu.csv.gz) | 1,656 | 4.31e-14 | 6.37e-13 | HH 334° | 6.83e-11 | HH 46° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN42P3-w-auto](../results/columns/coatHighN42P3-lu.csv.gz) | 1,656 | 4.31e-14 | 6.45e-13 | HH 270° | 6.9e-11 | HH 49° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN42P3-w-qr](../results/columns/coatHighN42P3-lu.csv.gz) | 1,656 | 4.31e-14 | 6.37e-13 | HH 334° | 6.82e-11 | HH 46° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN42P3-t-qr](../results/columns/coatHighN42P3-lu.csv.gz) | 1,656 | 1.52e-14 | 9.03e-13 | HH 261° | 7.55e-11 | HH 1° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN43P3-w-off](../results/columns/coatHighN43P3-lu.csv.gz) | 1,692 | 8.82e-14 | 5.98e-13 | HH 290° | 4.57e-11 | HH 52° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN43P3-w-auto](../results/columns/coatHighN43P3-lu.csv.gz) | 1,692 | 8.82e-14 | 6e-13 | HH 288° | 4.71e-11 | HH 56° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN43P3-w-qr](../results/columns/coatHighN43P3-lu.csv.gz) | 1,692 | 8.82e-14 | 5.98e-13 | HH 290° | 4.57e-11 | HH 51° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN43P3-t-qr](../results/columns/coatHighN43P3-lu.csv.gz) | 1,692 | 1.69e-14 | 8.47e-13 | HH 344° | 9.55e-11 | HH 208° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN44P3-w-off](../results/columns/coatHighN44P3-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [coatHighN44P3-w-auto](../results/columns/coatHighN44P3-lu.csv.gz) | 1,728 | 5.41e-14 | 8.72e-13 | HH 345° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [coatHighN44P3-w-qr](../results/columns/coatHighN44P3-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 4 | 0 |
| [coatHighN44P3-t-qr](../results/columns/coatHighN44P3-lu.csv.gz) | 1,728 | 1.38e-14 | 7.5e-13 | HH 74° | 1.51e-10 | VV 74° | 0 / 0 / 85 | 85 | 4 | 0 |
| [coatHighN45P3-w-off](../results/columns/coatHighN45P3-lu.csv.gz) | 1,764 | 3.6e-14 | 7.38e-13 | HH 157° | 7.08e-11 | HH 35° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN45P3-w-auto](../results/columns/coatHighN45P3-lu.csv.gz) | 1,764 | 3.6e-14 | 7.34e-13 | HH 158° | 7.7e-11 | HH 220° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN45P3-w-qr](../results/columns/coatHighN45P3-lu.csv.gz) | 1,764 | 3.6e-14 | 7.38e-13 | HH 157° | 7.08e-11 | HH 35° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN45P3-t-qr](../results/columns/coatHighN45P3-lu.csv.gz) | 1,764 | 2.36e-14 | 9.13e-13 | HH 273° | 8.5e-11 | HH 4° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN46P3-w-off](../results/columns/coatHighN46P3-lu.csv.gz) | 1,800 | 3.9e-14 | 7.44e-13 | HH 65° | 7.45e-11 | HH 210° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN46P3-w-auto](../results/columns/coatHighN46P3-lu.csv.gz) | 1,800 | 3.9e-14 | 7.47e-13 | HH 185° | 7.28e-11 | HH 198° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN46P3-w-qr](../results/columns/coatHighN46P3-lu.csv.gz) | 1,800 | 3.9e-14 | 7.44e-13 | HH 65° | 7.45e-11 | HH 210° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN46P3-t-qr](../results/columns/coatHighN46P3-lu.csv.gz) | 1,800 | 1.23e-14 | 9.39e-13 | HH 258° | 6.59e-11 | HH 346° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN47P3-w-off](../results/columns/coatHighN47P3-lu.csv.gz) | 1,836 | 3.57e-14 | 7.05e-13 | HH 158° | 6.68e-11 | HH 27° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN47P3-w-auto](../results/columns/coatHighN47P3-lu.csv.gz) | 1,836 | 3.57e-14 | 7.07e-13 | HH 152° | 6.73e-11 | HH 34° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN47P3-w-qr](../results/columns/coatHighN47P3-lu.csv.gz) | 1,836 | 3.57e-14 | 7.05e-13 | HH 158° | 6.67e-11 | HH 27° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN47P3-t-qr](../results/columns/coatHighN47P3-lu.csv.gz) | 1,836 | 2.24e-14 | 6.54e-13 | HH 271° | 4.7e-11 | HH 357° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN49P3-w-off](../results/columns/coatHighN49P3-lu.csv.gz) | 1,908 | 4.2e-14 | 6.88e-13 | HH 106° | 5.54e-11 | VV 88° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN49P3-w-auto](../results/columns/coatHighN49P3-lu.csv.gz) | 1,908 | 4.2e-14 | 6.89e-13 | HH 112° | 6.42e-11 | HH 255° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN49P3-w-qr](../results/columns/coatHighN49P3-lu.csv.gz) | 1,908 | 4.2e-14 | 6.88e-13 | HH 106° | 5.54e-11 | VV 88° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN49P3-t-qr](../results/columns/coatHighN49P3-lu.csv.gz) | 1,908 | 2.76e-14 | 7.67e-13 | HH 333° | 7.27e-11 | VV 276° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN50P3-w-off](../results/columns/coatHighN50P3-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 112° | 0 / 0 / 111 | 111 | 0 | 0 |
| [coatHighN50P3-w-auto](../results/columns/coatHighN50P3-lu.csv.gz) | 1,944 | 6.01e-14 | 9.35e-13 | HH 253° | 1.2e-10 | HH 113° | 0 / 0 / 117 | 117 | 0 | 0 |
| [coatHighN50P3-w-qr](../results/columns/coatHighN50P3-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 112° | 0 / 0 / 111 | 111 | 4 | 0 |
| [coatHighN50P3-t-qr](../results/columns/coatHighN50P3-lu.csv.gz) | 1,944 | 1.87e-14 | 8.25e-13 | HH 249° | 6.36e-11 | HH 3° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN51P3-w-off](../results/columns/coatHighN51P3-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN51P3-w-auto](../results/columns/coatHighN51P3-lu.csv.gz) | 1,980 | 3.53e-14 | 6.74e-13 | HH 72° | 6.63e-11 | HH 233° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN51P3-w-qr](../results/columns/coatHighN51P3-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN51P3-t-qr](../results/columns/coatHighN51P3-lu.csv.gz) | 1,980 | 1.93e-14 | 9.77e-13 | HH 86° | 1.01e-10 | HH 7° | 0 / 0 / 12 | 12 | 4 | 0 |
| [coatHighN52P3-w-off](../results/columns/coatHighN52P3-lu.csv.gz) | 2,016 | 5.82e-14 | 8.81e-13 | HH 65° | 8.08e-11 | HH 207° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN52P3-w-auto](../results/columns/coatHighN52P3-lu.csv.gz) | 2,016 | 5.82e-14 | 8.85e-13 | HH 54° | 8.29e-11 | HH 202° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN52P3-w-qr](../results/columns/coatHighN52P3-lu.csv.gz) | 2,016 | 5.82e-14 | 8.81e-13 | HH 65° | 8.08e-11 | HH 207° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN52P3-t-qr](../results/columns/coatHighN52P3-lu.csv.gz) | 2,016 | 9.93e-15 | 8.58e-13 | HH 259° | 7.91e-11 | HH 6° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN53P3-w-off](../results/columns/coatHighN53P3-lu.csv.gz) | 2,052 | 5.32e-14 | 8.41e-13 | HH 210° | 5.54e-11 | HH 245° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN53P3-w-auto](../results/columns/coatHighN53P3-lu.csv.gz) | 2,052 | 5.32e-14 | 8.55e-13 | HH 211° | 5.61e-11 | HH 248° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN53P3-w-qr](../results/columns/coatHighN53P3-lu.csv.gz) | 2,052 | 5.32e-14 | 8.41e-13 | HH 210° | 5.54e-11 | HH 245° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN53P3-t-qr](../results/columns/coatHighN53P3-lu.csv.gz) | 2,052 | 1.18e-14 | 9.18e-13 | HH 152° | 6.64e-11 | HH 62° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN54P3-w-off](../results/columns/coatHighN54P3-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.11e-11 | HH 228° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN54P3-w-auto](../results/columns/coatHighN54P3-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 238° | 8.01e-11 | HH 236° | 0 / 0 / 0 | 0 | 0 | 0 |
| [coatHighN54P3-w-qr](../results/columns/coatHighN54P3-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.11e-11 | HH 228° | 0 / 0 / 0 | 0 | 4 | 0 |
| [coatHighN54P3-t-qr](../results/columns/coatHighN54P3-lu.csv.gz) | 2,088 | 3.64e-14 | 1.06e-12 | HH 269° | 9.17e-11 | HH 8° | 0 / 125 / 0 | 125 | 4 | 0 |
| [coatHighN55P3-w-off](../results/columns/coatHighN55P3-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 0 | 0 |
| [coatHighN55P3-w-auto](../results/columns/coatHighN55P3-lu.csv.gz) | 2,148 | 1.08e-13 | 1.05e-12 | HH 253° | 1.62e-10 | VV 339° | 0 / 217 / 219 | 436 | 0 | 0 |
| [coatHighN55P3-w-qr](../results/columns/coatHighN55P3-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 4 | 0 |
| [coatHighN55P3-t-qr](../results/columns/coatHighN55P3-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 291° | 9.73e-11 | HH 10° | 0 / 46 / 0 | 46 | 4 | 0 |

## 41 · boundary

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [limit44t1-s-off](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 165° | 3.73e-10 | VV 4° | 0 / 722 / 441 | 722 | 0 | 0 |
| [limit44t1-t-off](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.38e-14 | 7.5e-13 | HH 74° | 1.51e-10 | VV 74° | 0 / 0 / 84 | 84 | 0 | 0 |
| [limit44t1-w-off](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.2e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [limit44t1-s-auto](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 167° | 3.72e-10 | VV 4° | 0 / 722 / 442 | 722 | 0 | 0 |
| [limit44t1-t-auto](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.38e-14 | 7.76e-13 | HH 253° | 1.51e-10 | VV 74° | 0 / 0 / 84 | 84 | 0 | 0 |
| [limit44t1-w-auto](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 5.41e-14 | 8.72e-13 | HH 345° | 1.2e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [limit44t1-s-qr](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 165° | 3.72e-10 | VV 4° | 0 / 722 / 441 | 722 | 4 | 0 |
| [limit44t1-t-qr](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1.38e-14 | 7.5e-13 | HH 74° | 1.51e-10 | VV 74° | 0 / 0 / 84 | 84 | 4 | 0 |
| [limit44t1-w-qr](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.2e-10 | VV 274° | 0 / 0 / 33 | 33 | 4 | 0 |
| [limit44t4-s-off](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 165° | 3.73e-10 | VV 5° | 0 / 722 / 440 | 722 | 0 | 0 |
| [limit44t4-t-off](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.38e-14 | 7.5e-13 | HH 74° | 1.51e-10 | VV 74° | 0 / 0 / 85 | 85 | 0 | 0 |
| [limit44t4-w-off](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [limit44t4-s-auto](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 167° | 3.73e-10 | VV 5° | 0 / 722 / 441 | 722 | 0 | 0 |
| [limit44t4-t-auto](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.38e-14 | 7.76e-13 | HH 253° | 1.51e-10 | VV 74° | 0 / 0 / 85 | 85 | 0 | 0 |
| [limit44t4-w-auto](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 5.41e-14 | 8.72e-13 | HH 345° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 0 | 0 |
| [limit44t4-s-qr](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.99e-13 | 7.07e-12 | HH 165° | 3.73e-10 | VV 5° | 0 / 722 / 440 | 722 | 4 | 0 |
| [limit44t4-t-qr](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 1.38e-14 | 7.5e-13 | HH 74° | 1.51e-10 | VV 74° | 0 / 0 / 85 | 85 | 4 | 0 |
| [limit44t4-w-qr](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 5.41e-14 | 8.65e-13 | HH 334° | 1.19e-10 | VV 274° | 0 / 0 / 33 | 33 | 4 | 0 |
| [limit50t1-s-off](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 347° | 3.82e-10 | HH 193° | 0 / 722 / 500 | 722 | 0 | 0 |
| [limit50t1-t-off](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 1.87e-14 | 8.25e-13 | HH 249° | 6.36e-11 | HH 3° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit50t1-w-off](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 111° | 0 / 0 / 111 | 111 | 0 | 0 |
| [limit50t1-s-auto](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 348° | 3.82e-10 | HH 192° | 0 / 722 / 500 | 722 | 0 | 0 |
| [limit50t1-t-auto](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 1.87e-14 | 8.35e-13 | HH 267° | 6.76e-11 | HH 187° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit50t1-w-auto](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 6.01e-14 | 9.35e-13 | HH 253° | 1.2e-10 | HH 113° | 0 / 0 / 118 | 118 | 0 | 0 |
| [limit50t1-s-qr](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 347° | 3.82e-10 | HH 193° | 0 / 722 / 500 | 722 | 4 | 0 |
| [limit50t1-t-qr](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 1.87e-14 | 8.25e-13 | HH 249° | 6.36e-11 | HH 3° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit50t1-w-qr](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 111° | 0 / 0 / 111 | 111 | 4 | 0 |
| [limit50t4-s-off](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 347° | 3.82e-10 | HH 193° | 0 / 722 / 501 | 722 | 0 | 0 |
| [limit50t4-t-off](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 1.87e-14 | 8.25e-13 | HH 249° | 6.36e-11 | HH 4° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit50t4-w-off](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 112° | 0 / 0 / 111 | 111 | 0 | 0 |
| [limit50t4-s-auto](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 348° | 3.82e-10 | HH 192° | 0 / 722 / 501 | 722 | 0 | 0 |
| [limit50t4-t-auto](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 1.87e-14 | 8.35e-13 | HH 267° | 6.75e-11 | HH 187° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit50t4-w-auto](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 6.01e-14 | 9.35e-13 | HH 253° | 1.2e-10 | HH 113° | 0 / 0 / 117 | 117 | 0 | 0 |
| [limit50t4-s-qr](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 7.27e-14 | 6.54e-12 | HH 347° | 3.82e-10 | HH 193° | 0 / 722 / 501 | 722 | 4 | 0 |
| [limit50t4-t-qr](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 1.87e-14 | 8.25e-13 | HH 249° | 6.36e-11 | HH 3° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit50t4-w-qr](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 6.01e-14 | 9.27e-13 | HH 244° | 1.19e-10 | HH 112° | 0 / 0 / 111 | 111 | 4 | 0 |
| [limit51t1-s-off](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 337° | 5.52e-10 | HH 195° | 0 / 722 / 619 | 722 | 0 | 0 |
| [limit51t1-t-off](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.93e-14 | 9.77e-13 | HH 86° | 1.01e-10 | HH 7° | 0 / 0 / 12 | 12 | 0 | 0 |
| [limit51t1-w-off](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit51t1-s-auto](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 336° | 5.54e-10 | HH 194° | 0 / 722 / 619 | 722 | 0 | 0 |
| [limit51t1-t-auto](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.93e-14 | 9.84e-13 | HH 89° | 1.01e-10 | HH 8° | 0 / 0 / 6 | 6 | 0 | 0 |
| [limit51t1-w-auto](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 3.53e-14 | 6.74e-13 | HH 72° | 6.63e-11 | HH 233° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit51t1-s-qr](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 337° | 5.52e-10 | HH 195° | 0 / 722 / 619 | 722 | 4 | 0 |
| [limit51t1-t-qr](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1.93e-14 | 9.77e-13 | HH 86° | 1.01e-10 | HH 7° | 0 / 0 / 12 | 12 | 4 | 0 |
| [limit51t1-w-qr](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit51t4-s-off](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 337° | 5.52e-10 | HH 195° | 0 / 722 / 619 | 722 | 0 | 0 |
| [limit51t4-t-off](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.93e-14 | 9.77e-13 | HH 86° | 1.01e-10 | HH 7° | 0 / 0 / 12 | 12 | 0 | 0 |
| [limit51t4-w-off](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit51t4-s-auto](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 336° | 5.54e-10 | HH 194° | 0 / 722 / 619 | 722 | 0 | 0 |
| [limit51t4-t-auto](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.93e-14 | 9.84e-13 | HH 89° | 1.01e-10 | HH 8° | 0 / 0 / 6 | 6 | 0 | 0 |
| [limit51t4-w-auto](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 3.53e-14 | 6.74e-13 | HH 72° | 6.63e-11 | HH 233° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit51t4-s-qr](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.02e-13 | 8.19e-12 | HH 337° | 5.52e-10 | HH 195° | 0 / 722 / 619 | 722 | 4 | 0 |
| [limit51t4-t-qr](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 1.93e-14 | 9.77e-13 | HH 86° | 1.01e-10 | HH 7° | 0 / 0 / 12 | 12 | 4 | 0 |
| [limit51t4-w-qr](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 3.53e-14 | 6.73e-13 | HH 72° | 5.73e-11 | HH 230° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit54t1-s-off](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 7.87e-14 | 8.08e-12 | HH 166° | 6.29e-10 | HH 92° | 0 / 722 / 555 | 722 | 0 | 0 |
| [limit54t1-t-off](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.64e-14 | 1.06e-12 | HH 269° | 9.17e-11 | HH 8° | 0 / 125 / 0 | 125 | 0 | 0 |
| [limit54t1-w-off](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.1e-11 | HH 228° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit54t1-s-auto](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 7.87e-14 | 8.07e-12 | HH 165° | 6.28e-10 | HH 92° | 0 / 722 / 555 | 722 | 0 | 0 |
| [limit54t1-t-auto](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.64e-14 | 1.07e-12 | HH 269° | 9.34e-11 | HH 10° | 0 / 127 / 0 | 127 | 0 | 0 |
| [limit54t1-w-auto](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 238° | 8e-11 | HH 236° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit54t1-s-qr](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 7.87e-14 | 8.08e-12 | HH 166° | 6.29e-10 | HH 92° | 0 / 722 / 555 | 722 | 4 | 0 |
| [limit54t1-t-qr](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.64e-14 | 1.06e-12 | HH 269° | 9.17e-11 | HH 8° | 0 / 125 / 0 | 125 | 4 | 0 |
| [limit54t1-w-qr](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.1e-11 | HH 227° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit54t4-s-off](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 7.87e-14 | 8.08e-12 | HH 166° | 6.29e-10 | HH 92° | 0 / 722 / 555 | 722 | 0 | 0 |
| [limit54t4-t-off](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.64e-14 | 1.06e-12 | HH 269° | 9.17e-11 | HH 8° | 0 / 125 / 0 | 125 | 0 | 0 |
| [limit54t4-w-off](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.11e-11 | HH 228° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit54t4-s-auto](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 7.87e-14 | 8.07e-12 | HH 165° | 6.28e-10 | HH 92° | 0 / 722 / 555 | 722 | 0 | 0 |
| [limit54t4-t-auto](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.64e-14 | 1.07e-12 | HH 269° | 9.33e-11 | HH 10° | 0 / 127 / 0 | 127 | 0 | 0 |
| [limit54t4-w-auto](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 238° | 8.01e-11 | HH 236° | 0 / 0 / 0 | 0 | 0 | 0 |
| [limit54t4-s-qr](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 7.87e-14 | 8.08e-12 | HH 166° | 6.29e-10 | HH 92° | 0 / 722 / 555 | 722 | 4 | 0 |
| [limit54t4-t-qr](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.64e-14 | 1.06e-12 | HH 269° | 9.17e-11 | HH 8° | 0 / 125 / 0 | 125 | 4 | 0 |
| [limit54t4-w-qr](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 3.73e-14 | 8.23e-13 | HH 237° | 8.11e-11 | HH 228° | 0 / 0 / 0 | 0 | 4 | 0 |
| [limit55t1-s-off](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.05e-13 | 8.95e-12 | HH 144° | 6.37e-10 | HH 100° | 0 / 722 / 453 | 722 | 0 | 0 |
| [limit55t1-t-off](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 291° | 9.73e-11 | HH 10° | 0 / 46 / 0 | 46 | 0 | 0 |
| [limit55t1-w-off](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 0 | 0 |
| [limit55t1-s-auto](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.05e-13 | 8.96e-12 | HH 144° | 6.38e-10 | HH 100° | 0 / 722 / 453 | 722 | 0 | 0 |
| [limit55t1-t-auto](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 300° | 9.68e-11 | HH 5° | 0 / 52 / 0 | 52 | 0 | 0 |
| [limit55t1-w-auto](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.08e-13 | 1.05e-12 | HH 253° | 1.62e-10 | VV 339° | 0 / 217 / 219 | 436 | 0 | 0 |
| [limit55t1-s-qr](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.05e-13 | 8.95e-12 | HH 144° | 6.37e-10 | HH 100° | 0 / 722 / 453 | 722 | 4 | 0 |
| [limit55t1-t-qr](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 291° | 9.73e-11 | HH 10° | 0 / 46 / 0 | 46 | 4 | 0 |
| [limit55t1-w-qr](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 4 | 0 |
| [limit55t4-s-off](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.05e-13 | 8.95e-12 | HH 144° | 6.37e-10 | HH 100° | 0 / 722 / 453 | 722 | 0 | 0 |
| [limit55t4-t-off](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 291° | 9.73e-11 | HH 10° | 0 / 46 / 0 | 46 | 0 | 0 |
| [limit55t4-w-off](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 0 | 0 |
| [limit55t4-s-auto](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.05e-13 | 8.96e-12 | HH 144° | 6.38e-10 | HH 100° | 0 / 722 / 453 | 722 | 0 | 0 |
| [limit55t4-t-auto](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 300° | 9.69e-11 | HH 5° | 0 / 52 / 0 | 52 | 0 | 0 |
| [limit55t4-w-auto](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.08e-13 | 1.05e-12 | HH 253° | 1.62e-10 | VV 339° | 0 / 217 / 219 | 436 | 0 | 0 |
| [limit55t4-s-qr](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.05e-13 | 8.95e-12 | HH 144° | 6.37e-10 | HH 100° | 0 / 722 / 453 | 722 | 4 | 0 |
| [limit55t4-t-qr](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.15e-14 | 1.02e-12 | HH 291° | 9.73e-11 | HH 10° | 0 / 46 / 0 | 46 | 4 | 0 |
| [limit55t4-w-qr](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 1.08e-13 | 1.04e-12 | HH 336° | 1.62e-10 | VV 339° | 0 / 210 / 220 | 414 | 4 | 0 |
| [limit56t1-s-off](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 130° | 9e-10 | HH 274° | 0 / 722 / 574 | 722 | 0 | 0 |
| [limit56t1-t-off](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 0 | 0 |
| [limit56t1-w-off](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 48 | 48 | 0 | 0 |
| [limit56t1-s-auto](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 132° | 8.99e-10 | HH 274° | 0 / 722 / 574 | 722 | 0 | 0 |
| [limit56t1-t-auto](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 1.01e-12 | HH 253° | 1.1e-10 | HH 184° | 0 / 2 / 17 | 19 | 0 | 0 |
| [limit56t1-w-auto](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 46 | 46 | 0 | 0 |
| [limit56t1-s-qr](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 130° | 9e-10 | HH 274° | 0 / 722 / 574 | 722 | 4 | 0 |
| [limit56t1-t-qr](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 4 | 0 |
| [limit56t1-w-qr](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 48 | 48 | 4 | 0 |
| [limit56t4-s-off](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 130° | 9e-10 | HH 274° | 0 / 722 / 574 | 722 | 0 | 0 |
| [limit56t4-t-off](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 0 | 0 |
| [limit56t4-w-off](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 0 | 0 |
| [limit56t4-s-auto](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 132° | 8.99e-10 | HH 274° | 0 / 722 / 574 | 722 | 0 | 0 |
| [limit56t4-t-auto](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 1.01e-12 | HH 253° | 1.1e-10 | HH 184° | 0 / 2 / 17 | 19 | 0 | 0 |
| [limit56t4-w-auto](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.71e-13 | HH 172° | 1.39e-10 | HH 253° | 0 / 0 / 45 | 45 | 0 | 0 |
| [limit56t4-s-qr](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 8.86e-14 | 8.31e-12 | HH 130° | 9e-10 | HH 274° | 0 / 722 / 574 | 722 | 4 | 0 |
| [limit56t4-t-qr](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 1.08e-14 | 9.79e-13 | HH 270° | 1.05e-10 | HH 192° | 0 / 0 / 28 | 28 | 4 | 0 |
| [limit56t4-w-qr](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 4.37e-14 | 9.57e-13 | HH 171° | 1.18e-10 | HH 244° | 0 / 0 / 50 | 50 | 4 | 0 |

## 43 · airbudget

| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|
| [air6t1-s-auto](../results/columns/air6t1-lu.csv.gz) | 17,060 | 8.25e-14 | 1.42e-13 | VV 360° | 4.31e-12 | HH 92° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air6t1-s-qr](../results/columns/air6t1-lu.csv.gz) | 17,060 | 8.25e-14 | 1.42e-13 | VV 0° | 3.47e-12 | HH 91° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air6t1-w-auto](../results/columns/air6t1-lu.csv.gz) | 17,060 | 1.24e-14 | 4e-14 | HH 2° | 2.22e-12 | HH 122° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air6t1-w-qr](../results/columns/air6t1-lu.csv.gz) | 17,060 | 1.24e-14 | 1.86e-14 | VV 2° | 1.84e-12 | VV 275° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air5t1-s-auto](../results/columns/air5t1-lu.csv.gz) | 14,282 | 3.34e-14 | 1.33e-13 | VV 1° | 3.84e-12 | HH 87° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air5t1-s-qr](../results/columns/air5t1-lu.csv.gz) | 14,282 | 3.34e-14 | 1.33e-13 | VV 1° | 3.67e-12 | VV 109° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air5t1-w-auto](../results/columns/air5t1-lu.csv.gz) | 14,282 | 1.54e-14 | 3.69e-14 | HH 2° | 1.9e-12 | HH 93° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air5t1-w-qr](../results/columns/air5t1-lu.csv.gz) | 14,282 | 1.54e-14 | 2.42e-14 | VV 359° | 1.58e-12 | VV 298° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air7t1-s-auto](../results/columns/air7t1-lu.csv.gz) | 19,946 | 1.96e-13 | 9.76e-14 | VV 180° | 4.46e-12 | HH 95° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air7t1-s-qr](../results/columns/air7t1-lu.csv.gz) | 19,946 | 1.38e-13 | 9.76e-14 | VV 180° | 2.04e-12 | HH 86° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air7t1-w-auto](../results/columns/air7t1-lu.csv.gz) | 19,946 | 3.52e-13 | 2.57e-14 | HH 188° | 3.76e-12 | HH 95° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air7t1-w-qr](../results/columns/air7t1-lu.csv.gz) | 19,946 | 1.76e-14 | 1.91e-14 | VV 1° | 1.47e-12 | VV 111° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air1t1-s-auto](../results/columns/air1t1-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air1t1-s-qr](../results/columns/air1t1-lu.csv.gz) | 2,940 | 2.26e-14 | 3.07e-13 | VV 179° | 1.93e-12 | VV 64° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air1t1-w-auto](../results/columns/air1t1-lu.csv.gz) | 2,940 | 7.39e-15 | 2.16e-14 | HH 253° | 7.86e-13 | HH 253° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air1t1-w-qr](../results/columns/air1t1-lu.csv.gz) | 2,940 | 7.38e-15 | 1.81e-14 | VV 356° | 6.48e-13 | VV 308° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air2t1-s-auto](../results/columns/air2t1-lu.csv.gz) | 5,730 | 1.59e-14 | 8.71e-14 | VV 180° | 8.17e-13 | VV 75° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air2t1-s-qr](../results/columns/air2t1-lu.csv.gz) | 5,730 | 1.59e-14 | 8.71e-14 | VV 180° | 8.16e-13 | VV 75° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air2t1-w-auto](../results/columns/air2t1-lu.csv.gz) | 5,730 | 4.45e-15 | 2.09e-14 | HH 324° | 4.73e-13 | HH 109° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air2t1-w-qr](../results/columns/air2t1-lu.csv.gz) | 5,730 | 4.46e-15 | 1.01e-14 | VV 174° | 3.84e-13 | VV 100° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air3t1-s-auto](../results/columns/air3t1-lu.csv.gz) | 8,608 | 1.42e-13 | 1.2e-13 | VV 1° | 2.72e-12 | VV 104° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air3t1-s-qr](../results/columns/air3t1-lu.csv.gz) | 8,608 | 1.42e-13 | 1.2e-13 | VV 1° | 2.73e-12 | VV 104° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air3t1-w-auto](../results/columns/air3t1-lu.csv.gz) | 8,608 | 7.43e-15 | 2.03e-14 | HH 335° | 1.03e-12 | VV 104° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air3t1-w-qr](../results/columns/air3t1-lu.csv.gz) | 8,608 | 7.44e-15 | 1.55e-14 | VV 359° | 1.03e-12 | VV 104° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air4t1-s-auto](../results/columns/air4t1-lu.csv.gz) | 11,392 | 4.66e-14 | 8.99e-14 | VV 180° | 2.14e-12 | HH 97° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air4t1-s-qr](../results/columns/air4t1-lu.csv.gz) | 11,392 | 4.66e-14 | 8.99e-14 | VV 180° | 1.68e-12 | VV 270° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air4t1-w-auto](../results/columns/air4t1-lu.csv.gz) | 11,392 | 5.04e-15 | 3.65e-14 | HH 354° | 2.26e-12 | HH 97° | 0 / 0 / 0 | 0 | 0 | 0 |
| [air4t1-w-qr](../results/columns/air4t1-lu.csv.gz) | 11,392 | 5.04e-15 | 1.26e-14 | VV 183° | 4.51e-13 | HH 270° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air8t1-s-auto](../results/columns/air8t1-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 360° | 2.48e-12 | VV 309° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air8t1-s-qr](../results/columns/air8t1-lu.csv.gz) | 22,730 | 9.68e-14 | 1.1e-13 | VV 0° | 2.48e-12 | VV 309° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air8t1-w-auto](../results/columns/air8t1-lu.csv.gz) | 22,730 | 4.02e-14 | 2.3e-14 | VV 47° | 4.22e-12 | VV 101° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air8t1-w-qr](../results/columns/air8t1-lu.csv.gz) | 22,730 | 4.02e-14 | 2.3e-14 | VV 47° | 4.22e-12 | VV 101° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air10t1-s-auto](../results/columns/air10t4-lu.csv.gz) | 28,402 | 2.47e-13 | 1.01e-13 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air10t1-s-qr](../results/columns/air10t4-lu.csv.gz) | 28,402 | 2.47e-13 | 1.01e-13 | VV 179° | 2.34e-12 | VV 235° | 0 / 0 / 0 | 0 | 4 | 0 |
| [air10t1-w-auto](../results/columns/air10t4-lu.csv.gz) | 28,402 | 1.57e-13 | 2e-14 | VV 163° | 2.15e-12 | VV 243° | 0 / 0 / 0 | 0 | 0 | 1 |
| [air10t1-w-qr](../results/columns/air10t4-lu.csv.gz) | 28,402 | 1.57e-13 | 2e-14 | VV 163° | 2.15e-12 | VV 243° | 0 / 0 / 0 | 0 | 4 | 0 |
