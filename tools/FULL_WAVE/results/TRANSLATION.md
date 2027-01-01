# Using translation as a check on monostatic fields

## What the full vector catches at a 1 dB threshold

On the main set it flags 17,902 of 44,169 channels, including 17,396 within 1 dB. It misses 0 of 25 errors above 3 dB. The largest quiet error is 1.1824 dB. On the weak set it flags 147 of 147 channels, including 71 within 1 dB. It misses 0 of 27 errors above 3 dB. The largest quiet error is 0 dB.

### Identity

Displacing a PEC surface along a constant vector t multiplies its monostatic field by exp(2jk r·t). Differentiate all three components independently. The [normal motion formula](NORMAL_MOTION.md) predicts

~~~text
g = ∫ n (k² Jᵦ·Jₐ − div Jᵦ div Jₐ) dS / (8πjk) = r Fᵦₐ.
~~~

Use complete currents recovered from mirror sectors, unit flux halves and exact second moments on flat panels. Use ordinary bilinear products. In each look transform both polarizations back from the symmetry sector before computing the length of the residual. Neither a closed PEC sheet with corners nor a discretized current is guaranteed to satisfy the smooth derivation. Even an exact translation derivative of a numerical solution would be insensitive to a fixed error in its amplitude. Keep the original fields. This experiment tests a warning only.

Parallel uses |r·g−F|. Vector uses ‖g−rF‖. Remesh uses the absolute twelve-site nearest-surface correction from the independent normal motion run. The alarm at D dB uses a discrepancy above (1−10^(−D/20))|F| with F computed. No reference enters that threshold. Count VV and HH separately against the exact series or the GHOST control. Main includes the peak through −40 dB per case. Weak continues down to 1e−12 of peak amplitude, exclusive. False counts flagged looks within 1 dB. Miss counts unflagged looks more than 3 dB off. Quiet shows the maximum absolute error on all unflagged looks, zero for an empty set.

| set | group | test | D | looks | flags | false / good | miss / bad | quiet dB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| main | all | parallel | 1 | 44,169 | 11,993 | 11,529 / 43,660 | 0 / 25 | 1.9138 |
| main | all | parallel | 3 | 44,169 | 1,919 | 1,622 / 43,660 | 0 / 25 | 2.7077 |
| main | all | vector | 1 | 44,169 | 17,902 | 17,396 / 43,660 | 0 / 25 | 1.1824 |
| main | all | vector | 3 | 44,169 | 4,810 | 4,365 / 43,660 | 0 / 25 | 1.9952 |
| main | all | remesh | 1 | 44,169 | 655 | 457 / 43,660 | 9 / 25 | 4.6416 |
| main | all | remesh | 3 | 44,169 | 45 | 26 / 43,660 | 19 / 25 | 6.6116 |
| main | small | parallel | 1 | 14,723 | 4,864 | 4,522 / 14,345 | 0 / 21 | 1.9138 |
| main | small | parallel | 3 | 14,723 | 1,037 | 816 / 14,345 | 0 / 21 | 2.7077 |
| main | small | vector | 1 | 14,723 | 7,034 | 6,659 / 14,345 | 0 / 21 | 1.1824 |
| main | small | vector | 3 | 14,723 | 2,528 | 2,187 / 14,345 | 0 / 21 | 1.9952 |
| main | small | remesh | 1 | 14,723 | 344 | 229 / 14,345 | 9 / 21 | 4.6416 |
| main | small | remesh | 3 | 14,723 | 29 | 20 / 14,345 | 19 / 21 | 6.6116 |
| main | medium | parallel | 1 | 14,723 | 4,079 | 3,959 / 14,594 | 0 / 4 | 1.3447 |
| main | medium | parallel | 3 | 14,723 | 628 | 554 / 14,594 | 0 / 4 | 2.6053 |
| main | medium | vector | 1 | 14,723 | 6,131 | 6,002 / 14,594 | 0 / 4 | 0.5974 |
| main | medium | vector | 3 | 14,723 | 1,481 | 1,379 / 14,594 | 0 / 4 | 1.9161 |
| main | medium | remesh | 1 | 14,723 | 311 | 228 / 14,594 | 0 / 4 | 2.1052 |
| main | medium | remesh | 3 | 14,723 | 16 | 6 / 14,594 | 0 / 4 | 2.8485 |
| main | large | parallel | 1 | 14,723 | 3,050 | 3,048 / 14,721 | 0 / 0 | 0.7076 |
| main | large | parallel | 3 | 14,723 | 254 | 252 / 14,721 | 0 / 0 | 0.93812 |
| main | large | vector | 1 | 14,723 | 4,737 | 4,735 / 14,721 | 0 / 0 | 0.23763 |
| main | large | vector | 3 | 14,723 | 801 | 799 / 14,721 | 0 / 0 | 0.47639 |
| main | large | remesh | 1 | 14,723 | 0 | 0 / 14,721 | 0 / 0 | 1.2247 |
| main | large | remesh | 3 | 14,723 | 0 | 0 / 14,721 | 0 / 0 | 1.2247 |
| main | ball | parallel | 1 | 17,376 | 0 | 0 / 17,376 | 0 / 0 | 0.79393 |
| main | ball | parallel | 3 | 17,376 | 0 | 0 / 17,376 | 0 / 0 | 0.79393 |
| main | ball | vector | 1 | 17,376 | 0 | 0 / 17,376 | 0 / 0 | 0.79393 |
| main | ball | vector | 3 | 17,376 | 0 | 0 / 17,376 | 0 / 0 | 0.79393 |
| main | ball | remesh | 1 | 17,376 | 8 | 8 / 17,376 | 0 / 0 | 0.79393 |
| main | ball | remesh | 3 | 17,376 | 0 | 0 / 17,376 | 0 / 0 | 0.79393 |
| main | can | parallel | 1 | 12,996 | 5,650 | 5,428 / 12,744 | 0 / 10 | 1.9138 |
| main | can | parallel | 3 | 12,996 | 776 | 658 / 12,744 | 0 / 10 | 2.7077 |
| main | can | vector | 1 | 12,996 | 8,710 | 8,458 / 12,744 | 0 / 10 | 0.7684 |
| main | can | vector | 3 | 12,996 | 2,446 | 2,220 / 12,744 | 0 / 10 | 1.9952 |
| main | can | remesh | 1 | 12,996 | 402 | 284 / 12,744 | 2 / 10 | 3.0543 |
| main | can | remesh | 3 | 12,996 | 40 | 24 / 12,744 | 4 / 10 | 3.1109 |
| main | disk | parallel | 1 | 8,670 | 3,900 | 3,844 / 8,612 | 0 / 0 | 1.2848 |
| main | disk | parallel | 3 | 8,670 | 496 | 444 / 8,612 | 0 / 0 | 1.494 |
| main | disk | vector | 1 | 8,670 | 5,868 | 5,810 / 8,612 | 0 / 0 | 0.52102 |
| main | disk | vector | 3 | 8,670 | 1,226 | 1,168 / 8,612 | 0 / 0 | 0.88542 |
| main | disk | remesh | 1 | 8,670 | 0 | 0 / 8,612 | 0 / 0 | 2.1701 |
| main | disk | remesh | 3 | 8,670 | 0 | 0 / 8,612 | 0 / 0 | 2.1701 |
| main | spindle | parallel | 1 | 4,290 | 1,996 | 1,826 / 4,107 | 0 / 12 | 1.5917 |
| main | spindle | parallel | 3 | 4,290 | 457 | 345 / 4,107 | 0 / 12 | 2.2497 |
| main | spindle | vector | 1 | 4,290 | 2,688 | 2,508 / 4,107 | 0 / 12 | 1.1824 |
| main | spindle | vector | 3 | 4,290 | 786 | 641 / 4,107 | 0 / 12 | 1.9161 |
| main | spindle | remesh | 1 | 4,290 | 242 | 164 / 4,107 | 6 / 12 | 4.6416 |
| main | spindle | remesh | 3 | 4,290 | 5 | 2 / 4,107 | 12 / 12 | 6.6116 |
| main | fin | parallel | 1 | 399 | 179 | 167 / 387 | 0 / 2 | 0.23401 |
| main | fin | parallel | 3 | 399 | 80 | 68 / 387 | 0 / 2 | 0.42952 |
| main | fin | vector | 1 | 399 | 263 | 251 / 387 | 0 / 2 | 0.077972 |
| main | fin | vector | 3 | 399 | 142 | 130 / 387 | 0 / 2 | 0.42952 |
| main | fin | remesh | 1 | 399 | 2 | 0 / 387 | 0 / 2 | 1.8975 |
| main | fin | remesh | 3 | 399 | 0 | 0 / 387 | 2 / 2 | 3.1315 |
| main | duct | parallel | 1 | 438 | 268 | 264 / 434 | 0 / 1 | 0.43502 |
| main | duct | parallel | 3 | 438 | 110 | 107 / 434 | 0 / 1 | 1.305 |
| main | duct | vector | 1 | 438 | 373 | 369 / 434 | 0 / 1 | 0.099468 |
| main | duct | vector | 3 | 438 | 210 | 206 / 434 | 0 / 1 | 0.38838 |
| main | duct | remesh | 1 | 438 | 1 | 1 / 434 | 1 / 1 | 3.3579 |
| main | duct | remesh | 3 | 438 | 0 | 0 / 434 | 1 / 1 | 3.3579 |
| weak | all | parallel | 1 | 147 | 137 | 63 / 71 | 0 / 27 | 1.9572 |
| weak | all | parallel | 3 | 147 | 117 | 50 / 71 | 0 / 27 | 2.8314 |
| weak | all | vector | 1 | 147 | 147 | 71 / 71 | 0 / 27 | 0 |
| weak | all | vector | 3 | 147 | 137 | 62 / 71 | 0 / 27 | 1.6913 |
| weak | all | remesh | 1 | 147 | 46 | 12 / 71 | 11 / 27 | 9.7482 |
| weak | all | remesh | 3 | 147 | 20 | 5 / 71 | 21 / 27 | 11.66 |
| weak | small | parallel | 1 | 49 | 47 | 15 / 17 | 0 / 17 | 0.96169 |
| weak | small | parallel | 3 | 49 | 43 | 12 / 17 | 0 / 17 | 1.7251 |
| weak | small | vector | 1 | 49 | 49 | 17 / 17 | 0 / 17 | 0 |
| weak | small | vector | 3 | 49 | 47 | 15 / 17 | 0 / 17 | 0.96169 |
| weak | small | remesh | 1 | 49 | 20 | 2 / 17 | 6 / 17 | 9.7482 |
| weak | small | remesh | 3 | 49 | 4 | 0 / 17 | 14 / 17 | 11.66 |
| weak | medium | parallel | 1 | 49 | 44 | 19 / 22 | 0 / 8 | 1.9572 |
| weak | medium | parallel | 3 | 49 | 40 | 19 / 22 | 0 / 8 | 2.8314 |
| weak | medium | vector | 1 | 49 | 49 | 22 / 22 | 0 / 8 | 0 |
| weak | medium | vector | 3 | 49 | 45 | 19 / 22 | 0 / 8 | 1.6913 |
| weak | medium | remesh | 1 | 49 | 24 | 10 / 22 | 4 / 8 | 4.6639 |
| weak | medium | remesh | 3 | 49 | 16 | 5 / 22 | 5 / 8 | 4.6639 |
| weak | large | parallel | 1 | 49 | 46 | 29 / 32 | 0 / 2 | 0.088524 |
| weak | large | parallel | 3 | 49 | 34 | 19 / 32 | 0 / 2 | 1.2018 |
| weak | large | vector | 1 | 49 | 49 | 32 / 32 | 0 / 2 | 0 |
| weak | large | vector | 3 | 49 | 45 | 28 / 32 | 0 / 2 | 0.16294 |
| weak | large | remesh | 1 | 49 | 2 | 0 / 32 | 1 / 2 | 3.7407 |
| weak | large | remesh | 3 | 49 | 0 | 0 / 32 | 2 / 2 | 4.3366 |
| weak | can | parallel | 1 | 36 | 36 | 10 / 10 | 0 / 12 | 0 |
| weak | can | parallel | 3 | 36 | 36 | 10 / 10 | 0 / 12 | 0 |
| weak | can | vector | 1 | 36 | 36 | 10 / 10 | 0 / 12 | 0 |
| weak | can | vector | 3 | 36 | 36 | 10 / 10 | 0 / 12 | 0 |
| weak | can | remesh | 1 | 36 | 16 | 4 / 10 | 4 / 12 | 9.7482 |
| weak | can | remesh | 3 | 36 | 8 | 2 / 10 | 8 / 12 | 9.7482 |
| weak | disk | parallel | 1 | 18 | 18 | 10 / 10 | 0 / 0 | 0 |
| weak | disk | parallel | 3 | 18 | 14 | 8 / 10 | 0 / 0 | 1.2018 |
| weak | disk | vector | 1 | 18 | 18 | 10 / 10 | 0 / 0 | 0 |
| weak | disk | vector | 3 | 18 | 18 | 10 / 10 | 0 / 0 | 0 |
| weak | disk | remesh | 1 | 18 | 0 | 0 / 10 | 0 / 0 | 2.3678 |
| weak | disk | remesh | 3 | 18 | 0 | 0 / 10 | 0 / 0 | 2.3678 |
| weak | spindle | parallel | 1 | 54 | 44 | 21 / 29 | 0 / 8 | 1.9572 |
| weak | spindle | parallel | 3 | 54 | 30 | 12 / 29 | 0 / 8 | 2.8314 |
| weak | spindle | vector | 1 | 54 | 54 | 29 / 29 | 0 / 8 | 0 |
| weak | spindle | vector | 3 | 54 | 44 | 20 / 29 | 0 / 8 | 1.6913 |
| weak | spindle | remesh | 1 | 54 | 26 | 8 / 29 | 2 / 8 | 7.8624 |
| weak | spindle | remesh | 3 | 54 | 12 | 3 / 29 | 6 / 8 | 11.66 |
| weak | fin | parallel | 1 | 39 | 39 | 22 / 22 | 0 / 7 | 0 |
| weak | fin | parallel | 3 | 39 | 37 | 20 / 22 | 0 / 7 | 0.03759 |
| weak | fin | vector | 1 | 39 | 39 | 22 / 22 | 0 / 7 | 0 |
| weak | fin | vector | 3 | 39 | 39 | 22 / 22 | 0 / 7 | 0 |
| weak | fin | remesh | 1 | 39 | 4 | 0 / 22 | 5 / 7 | 6.1241 |
| weak | fin | remesh | 3 | 39 | 0 | 0 / 22 | 7 / 7 | 6.1241 |

## Cost and reference error

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota, one process per row. Wall and CPU seconds include mesh, field, diagnostic and export. Test time covers the last current calculation and frame transformation. Peak process RSS in MiB. ΔF is maximum complex error divided by reference peak. P and V are maximum parallel and vector discrepancy divided by computed peak, including cross-polar terms. [Fields](translation.npz) and [looks outside 1 dB](translation_misses.csv).

| setting | currents | directions | wall s | CPU s | test s | MiB | main % ≤1 | >3 | max dB | weak >3 | weak max dB | ΔF | P | V |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball-1-small | 276 | 364 | 12.24 | 2.00 | 0.11 | 82.6 | 100.000 | 0 | 0.58143 | 0 | 0 | 0.07242 | 0.0382 | 0.03824 |
| ball-1.3091-small | 276 | 364 | 8.14 | 1.91 | 0.128 | 82.7 | 100.000 | 0 | 0.79393 | 0 | 0 | 0.1069 | 0.04065 | 0.0419 |
| ball-2-small | 468 | 364 | 25.67 | 2.76 | 0.448 | 93.0 | 100.000 | 0 | 0.19023 | 0 | 0 | 0.03651 | 0.0677 | 0.07063 |
| ball-3-small | 984 | 364 | 8.67 | 2.48 | 0.193 | 122.1 | 100.000 | 0 | 0.14917 | 0 | 0 | 0.02154 | 0.01742 | 0.02681 |
| can-0.75-small | 312 | 361 | 10.81 | 0.91 | 0.102 | 83.5 | 97.652 | 0 | 1.44 | 0 | 0 | 0.06104 | 0.1413 | 0.1436 |
| can-1.5-small | 816 | 361 | 22.25 | 2.08 | 0.21 | 113.9 | 96.255 | 2 | 3.0543 | 4 | 9.7482 | 0.0165 | 0.07688 | 0.08474 |
| can-2-small | 1,560 | 361 | 43.16 | 3.09 | 0.687 | 157.3 | 93.065 | 4 | 3.9694 | 4 | 7.3569 | 0.02258 | 0.1082 | 0.1082 |
| disk-1.5-small | 408 | 361 | 8.55 | 1.33 | 0.04 | 89.3 | 97.372 | 0 | 2.1701 | 0 | 1.4514 | 0.008611 | 0.09138 | 0.09138 |
| disk-3-small | 1,080 | 361 | 14.07 | 2.16 | 0.371 | 129.1 | 99.030 | 0 | 1.8533 | 0 | 2.3678 | 0.01137 | 0.04752 | 0.04752 |
| spindle-1-small | 1,200 | 718 | 4.72 | 2.56 | 0.444 | 231.4 | 91.259 | 12 | 6.6116 | 4 | 11.66 | 0.06315 | 0.1436 | 0.1569 |
| fin-1.7-small | 456 | 37 | 1.09 | 0.77 | 0.0146 | 67.9 | 92.481 | 2 | 3.1315 | 5 | 6.1241 | 0.007241 | 0.1451 | 0.1451 |
| duct-2.4-small | 1,440 | 73 | 42.41 | 4.06 | 0.0317 | 87.5 | 97.945 | 1 | 3.3579 | 0 | 0 | 0.03644 | 0.2812 | 0.2812 |
| ball-1-medium | 1,260 | 364 | 16.43 | 3.50 | 0.257 | 137.4 | 100.000 | 0 | 0.028178 | 0 | 0 | 0.003639 | 0.00912 | 0.00912 |
| ball-1.3091-medium | 1,260 | 364 | 19.24 | 3.78 | 0.334 | 137.9 | 100.000 | 0 | 0.042524 | 0 | 0 | 0.006411 | 0.008614 | 0.009189 |
| ball-2-medium | 1,260 | 364 | 24.17 | 3.00 | 1.93 | 137.8 | 100.000 | 0 | 0.030675 | 0 | 0 | 0.01393 | 0.02459 | 0.03246 |
| ball-3-medium | 1,416 | 364 | 15.18 | 3.34 | 0.317 | 146.9 | 100.000 | 0 | 0.091158 | 0 | 0 | 0.01575 | 0.02292 | 0.0523 |
| can-0.75-medium | 1,464 | 361 | 20.78 | 2.72 | 0.456 | 151.5 | 100.000 | 0 | 0.31624 | 0 | 0 | 0.01222 | 0.1479 | 0.1479 |
| can-1.5-medium | 1,464 | 361 | 17.41 | 2.53 | 4 | 151.6 | 96.255 | 4 | 4.7611 | 2 | 5.0162 | 0.02029 | 0.05861 | 0.07663 |
| can-2-medium | 2,400 | 361 | 74.66 | 5.64 | 0.58 | 206.7 | 99.445 | 0 | 2.1052 | 2 | 4.6639 | 0.01049 | 0.08058 | 0.08058 |
| disk-1.5-medium | 1,704 | 361 | 5.29 | 2.75 | 0.445 | 166.4 | 100.000 | 0 | 0.96198 | 0 | 0.80697 | 0.00538 | 0.04602 | 0.04602 |
| disk-3-medium | 1,752 | 361 | 5.50 | 5.11 | 0.985 | 169.2 | 99.584 | 0 | 1.6303 | 0 | 1.5246 | 0.008173 | 0.04122 | 0.04122 |
| spindle-1-medium | 1,560 | 718 | 7.30 | 5.48 | 1.16 | 269.2 | 95.944 | 0 | 2.4703 | 2 | 5.8991 | 0.02379 | 0.1181 | 0.1288 |
| fin-1.7-medium | 1,680 | 37 | 3.65 | 1.22 | 0.0668 | 77.7 | 98.496 | 0 | 1.1173 | 2 | 3.9385 | 0.003603 | 0.05083 | 0.05083 |
| duct-2.4-medium | 2,160 | 73 | 8.10 | 6.32 | 0.0969 | 102.6 | 99.315 | 0 | 1.0366 | 0 | 0 | 0.01819 | 0.2118 | 0.2118 |
| ball-1-large | 3,240 | 364 | 33.10 | 6.83 | 0.585 | 262.0 | 100.000 | 0 | 0.026319 | 0 | 0 | 0.003312 | 0.00387 | 0.00387 |
| ball-1.3091-large | 3,240 | 364 | 26.49 | 6.99 | 1.35 | 262.2 | 100.000 | 0 | 0.031318 | 0 | 0 | 0.005539 | 0.002836 | 0.003291 |
| ball-2-large | 3,240 | 364 | 52.80 | 7.90 | 1.8 | 262.1 | 100.000 | 0 | 0.018152 | 0 | 0 | 0.01121 | 0.009945 | 0.009998 |
| ball-3-large | 3,240 | 364 | 78.16 | 7.32 | 0.37 | 261.9 | 100.000 | 0 | 0.041987 | 0 | 0 | 0.01009 | 0.006371 | 0.0147 |
| can-0.75-large | 4,056 | 361 | 62.13 | 8.74 | 2.49 | 325.5 | 100.000 | 0 | 0.059542 | 0 | 0 | 0.004067 | 0.1069 | 0.1069 |
| can-1.5-large | 4,056 | 361 | 9.38 | 8.06 | 0.371 | 325.1 | 100.000 | 0 | 0.51458 | 0 | 2.3941 | 0.00517 | 0.0393 | 0.05393 |
| can-2-large | 4,056 | 361 | 22.04 | 8.70 | 1.68 | 325.5 | 99.861 | 0 | 1.2247 | 0 | 2.7405 | 0.007979 | 0.05916 | 0.05916 |
| disk-1.5-large | 3,936 | 361 | 16.71 | 6.68 | 0.282 | 317.8 | 100.000 | 0 | 0.30859 | 0 | 0.15087 | 0.002733 | 0.04028 | 0.04028 |
| disk-3-large | 3,936 | 361 | 7.25 | 4.53 | 0.335 | 317.6 | 100.000 | 0 | 0.95227 | 0 | 1.2018 | 0.003834 | 0.02881 | 0.02881 |
| spindle-1-large | 4,608 | 718 | 20.15 | 16.83 | 1.19 | 655.7 | 100.000 | 0 | 0.75896 | 2 | 4.3366 | 0.005621 | 0.08405 | 0.08825 |
| fin-1.7-large | 4,176 | 37 | 3.35 | 2.74 | 0.0396 | 118.9 | 100.000 | 0 | 0.74604 | 0 | 2.9812 | 0.002535 | 0.03409 | 0.03409 |
| duct-2.4-large | 4,464 | 73 | 25.99 | 12.23 | 1.46 | 185.5 | 100.000 | 0 | 0.85977 | 0 | 0 | 0.01055 | 0.1192 | 0.1297 |


## Repeat from tools/FULL_WAVE

Run the normal motion reproduction first to prepare the same reference fields and the remesh comparator.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.translation_test ball 1 small || exit
  nice -n 19 python -m checks.translation_test ball 1.3091 small || exit
  nice -n 19 python -m checks.translation_test ball 2 small || exit
  nice -n 19 python -m checks.translation_test ball 3 small || exit
  nice -n 19 python -m checks.translation_test can 0.75 small || exit
  nice -n 19 python -m checks.translation_test can 1.5 small || exit
  nice -n 19 python -m checks.translation_test can 2 small || exit
  nice -n 19 python -m checks.translation_test disk 1.5 small || exit
  nice -n 19 python -m checks.translation_test disk 3 small || exit
  nice -n 19 python -m checks.translation_test spindle 1 small || exit
  nice -n 19 python -m checks.translation_test fin 1.7 small || exit
  nice -n 19 python -m checks.translation_test duct 2.4 small || exit
) >results/translation_small.jsonl
(
  nice -n 19 python -m checks.translation_test ball 1 medium || exit
  nice -n 19 python -m checks.translation_test ball 1.3091 medium || exit
  nice -n 19 python -m checks.translation_test ball 2 medium || exit
  nice -n 19 python -m checks.translation_test ball 3 medium || exit
  nice -n 19 python -m checks.translation_test can 0.75 medium || exit
  nice -n 19 python -m checks.translation_test can 1.5 medium || exit
  nice -n 19 python -m checks.translation_test can 2 medium || exit
  nice -n 19 python -m checks.translation_test disk 1.5 medium || exit
  nice -n 19 python -m checks.translation_test disk 3 medium || exit
  nice -n 19 python -m checks.translation_test spindle 1 medium || exit
  nice -n 19 python -m checks.translation_test fin 1.7 medium || exit
  nice -n 19 python -m checks.translation_test duct 2.4 medium || exit
) >results/translation_medium.jsonl
(
  nice -n 19 python -m checks.translation_test ball 1 large || exit
  nice -n 19 python -m checks.translation_test ball 1.3091 large || exit
  nice -n 19 python -m checks.translation_test ball 2 large || exit
  nice -n 19 python -m checks.translation_test ball 3 large || exit
  nice -n 19 python -m checks.translation_test can 0.75 large || exit
  nice -n 19 python -m checks.translation_test can 1.5 large || exit
  nice -n 19 python -m checks.translation_test can 2 large || exit
  nice -n 19 python -m checks.translation_test disk 1.5 large || exit
  nice -n 19 python -m checks.translation_test disk 3 large || exit
  nice -n 19 python -m checks.translation_test spindle 1 large || exit
  nice -n 19 python -m checks.translation_test fin 1.7 large || exit
  nice -n 19 python -m checks.translation_test duct 2.4 large || exit
) >results/translation_large.jsonl
python -m checks.translation_report --collect
~~~
