# P3 mesh sensitivity at 1 GHz

[Findings](../COUNTEREXAMPLES.md) · [All gates, peaks and changes](../results/p3_grid.csv) · [Exact failed columns](../results/transitions.csv.gz) · [Smaller witnesses](witnesses.md)

Both contours receive the same requested count. Panel generation determines the final unknown count. Each row includes VV and HH with the full 256 + 105 split. Counts use the union of P, E and F failures, once per column. W and T denote weighted and tight. New and cleared compare weighted support against weighted ordinary, using exact column membership at identical positions. The last two columns give peak normalized field discrepancies. Links go to the full comparisons. Dashes indicate an untested combination.

The tile path cannot establish an H-matrix fitting effect. The QR column counts only the support reductions on the weighted run. Each row is an independent observation. Slightly changing the input can change both matrix approximation and discretization.

## coatHigh

| Count | Unknowns | Threads | Factor | QR calls | W off | W auto | W support | T support | New | Cleared | W peak F | T peak F |
|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [24](../results/columns/coatHighN24P3-lu.csv.gz) | 1,008 | 4 | Tile | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8.537e-12 | 8.537e-12 |
| [25](../results/columns/coatHighN25P3-lu.csv.gz) | 1,044 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2.368e-11 | 1.463e-11 |
| [26](../results/columns/coatHighN26P3-lu.csv.gz) | 1,080 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1.459e-11 | 1.84e-11 |
| [27](../results/columns/coatHighN27P3-lu.csv.gz) | 1,116 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2.845e-11 | 1.794e-11 |
| [28](../results/columns/coatHighN28P3-lu.csv.gz) | 1,152 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1.666e-11 | 2.853e-11 |
| [29](../results/columns/coatHighN29P3-lu.csv.gz) | 1,188 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2.442e-11 | 1.875e-11 |
| [30](../results/columns/coatHighN30P3-lu.csv.gz) | 1,224 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2.267e-11 | 1.893e-11 |
| [31](../results/columns/coatHighN31P3-lu.csv.gz) | 1,260 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2.252e-11 | 2.536e-11 |
| [32](../results/columns/coatHighN32P3-lu.csv.gz) | 1,296 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1.661e-11 | 2.096e-11 |
| [33](../results/columns/coatHighN33P3-lu.csv.gz) | 1,332 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3.634e-11 | 1.31e-11 |
| [34](../results/columns/coatHighN34P3-lu.csv.gz) | 1,368 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3.958e-11 | 2.266e-11 |
| [35](../results/columns/coatHighN35P3-lu.csv.gz) | 1,404 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1.444e-11 | 2.549e-11 |
| [36](../results/columns/coatHighN36P3-lu.csv.gz) | 1,440 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3.576e-11 | 3.02e-11 |
| [37](../results/columns/coatHighN37P3-lu.csv.gz) | 1,476 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1.591e-11 | 2.429e-11 |
| [38](../results/columns/coatHighN38P3-lu.csv.gz) | 1,512 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 4.143e-11 | 3.425e-11 |
| [39](../results/columns/coatHighN39P3-lu.csv.gz) | 1,548 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3.392e-11 | 7.049e-11 |
| [40](../results/columns/coatHighN40P3-lu.csv.gz) | 1,584 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5.276e-11 | 5.34e-11 |
| [41](../results/columns/coatHighN41P3-lu.csv.gz) | 1,620 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4.341e-11 | 5.846e-11 |
| [42](../results/columns/coatHighN42P3-lu.csv.gz) | 1,656 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 6.824e-11 | 7.554e-11 |
| [43](../results/columns/coatHighN43P3-lu.csv.gz) | 1,692 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4.573e-11 | 9.549e-11 |
| [44](../results/columns/coatHighN44P3-lu.csv.gz) | 1,728 | 4 | H | 4 | 33 | 33 | 33 | 85 | 0 | 0 | 1.193e-10 | 1.507e-10 |
| [44](../results/columns/limit44t4-lu.csv.gz) | 1,728 | 4 | H | 4 | 33 | 33 | 33 | 85 | 0 | 0 | 1.193e-10 | 1.507e-10 |
| [44](../results/columns/limit44t1-lu.csv.gz) | 1,728 | 1 | H | 4 | 33 | 33 | 33 | 84 | 0 | 0 | 1.198e-10 | 1.509e-10 |
| [45](../results/columns/coatHighN45P3-lu.csv.gz) | 1,764 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 7.082e-11 | 8.502e-11 |
| [46](../results/columns/coatHighN46P3-lu.csv.gz) | 1,800 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 7.451e-11 | 6.588e-11 |
| [47](../results/columns/coatHighN47P3-lu.csv.gz) | 1,836 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 6.674e-11 | 4.702e-11 |
| [48](../results/columns/coatHighN48P3-lu.csv.gz) | 1,872 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 6.598e-11 | 5.337e-11 |
| [49](../results/columns/coatHighN49P3-lu.csv.gz) | 1,908 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5.538e-11 | 7.27e-11 |
| [50](../results/columns/coatHighN50P3-lu.csv.gz) | 1,944 | 4 | H | 4 | 111 | 117 | 111 | 0 | 1 | 7 | 1.187e-10 | 6.359e-11 |
| [50](../results/columns/limit50t4-lu.csv.gz) | 1,944 | 4 | H | 4 | 111 | 117 | 111 | 0 | 1 | 7 | 1.187e-10 | 6.359e-11 |
| [50](../results/columns/limit50t1-lu.csv.gz) | 1,944 | 1 | H | 4 | 111 | 118 | 111 | 0 | 1 | 8 | 1.186e-10 | 6.362e-11 |
| [51](../results/columns/coatHighN51P3-lu.csv.gz) | 1,980 | 4 | H | 4 | 0 | 0 | 0 | 12 | 0 | 0 | 5.728e-11 | 1.01e-10 |
| [51](../results/columns/limit51t4-lu.csv.gz) | 1,980 | 4 | H | 4 | 0 | 0 | 0 | 12 | 0 | 0 | 5.728e-11 | 1.01e-10 |
| [51](../results/columns/limit51t1-lu.csv.gz) | 1,980 | 1 | H | 4 | 0 | 0 | 0 | 12 | 0 | 0 | 5.728e-11 | 1.011e-10 |
| [52](../results/columns/coatHighN52P3-lu.csv.gz) | 2,016 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 8.076e-11 | 7.906e-11 |
| [53](../results/columns/coatHighN53P3-lu.csv.gz) | 2,052 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5.543e-11 | 6.644e-11 |
| [54](../results/columns/coatHighN54P3-lu.csv.gz) | 2,088 | 4 | H | 4 | 0 | 0 | 0 | 125 | 0 | 0 | 8.105e-11 | 9.167e-11 |
| [54](../results/columns/limit54t4-lu.csv.gz) | 2,088 | 4 | H | 4 | 0 | 0 | 0 | 125 | 0 | 0 | 8.105e-11 | 9.167e-11 |
| [54](../results/columns/limit54t1-lu.csv.gz) | 2,088 | 1 | H | 4 | 0 | 0 | 0 | 125 | 0 | 0 | 8.099e-11 | 9.169e-11 |
| [55](../results/columns/coatHighN55P3-lu.csv.gz) | 2,148 | 4 | H | 4 | 414 | 436 | 414 | 46 | 4 | 26 | 1.62e-10 | 9.731e-11 |
| [55](../results/columns/limit55t4-lu.csv.gz) | 2,148 | 4 | H | 4 | 414 | 436 | 414 | 46 | 4 | 26 | 1.62e-10 | 9.731e-11 |
| [55](../results/columns/limit55t1-lu.csv.gz) | 2,148 | 1 | H | 4 | 414 | 436 | 414 | 46 | 4 | 26 | 1.619e-10 | 9.727e-11 |
| [56](../results/columns/again56t4-lu.csv.gz) | 2,184 | 4 | H | 4 | 50 | 45 | 50 | 28 | 5 | 0 | 1.177e-10 | 1.05e-10 |
| [56](../results/columns/coatHighN56P3-lu.csv.gz) | 2,184 | 4 | H | 4 | 50 | 45 | 50 | 28 | 5 | 0 | 1.177e-10 | 1.05e-10 |
| [56](../results/columns/limit56t4-lu.csv.gz) | 2,184 | 4 | H | 4 | 50 | 45 | 50 | 28 | 5 | 0 | 1.177e-10 | 1.05e-10 |
| [56](../results/columns/again56t1-lu.csv.gz) | 2,184 | 1 | H | 4 | 48 | 46 | 48 | 28 | 2 | 0 | 1.178e-10 | 1.05e-10 |
| [56](../results/columns/limit56t1-lu.csv.gz) | 2,184 | 1 | H | 4 | 48 | 46 | 48 | 28 | 2 | 0 | 1.178e-10 | 1.05e-10 |
| [64](../results/columns/coatHighN64P3-lu.csv.gz) | 2,472 | 4 | H | 4 | 73 | 73 | 73 | 323 | 0 | 0 | 1.405e-10 | 1.168e-10 |
| [72](../results/columns/coatHighN72P3-lu.csv.gz) | 2,760 | 4 | H | 4 | 40 | 96 | 40 | 293 | 0 | 56 | 9.138e-11 | 1.128e-10 |
| [80](../results/columns/coatHighN80P3-lu.csv.gz) | 3,048 | 4 | H | 4 | 361 | 361 | 361 | 604 | 0 | 0 | 1.516e-10 | 3.026e-10 |
| [88](../results/columns/coatHighN88P3-lu.csv.gz) | 3,384 | 4 | H | 4 | 426 | 426 | 425 | 566 | 0 | 1 | 1.931e-10 | 1.584e-10 |
| [96](../results/columns/coatHighN96P3-lu.csv.gz) | 3,672 | 4 | H | 4 | 361 | 361 | 361 | 361 | 0 | 0 | 9.739e-11 | 1.416e-10 |
| [104](../results/columns/coatHighN104P3-lu.csv.gz) | 3,960 | 4 | H | 4 | 530 | 530 | 530 | 361 | 0 | 0 | 6.965e-10 | 1.575e-10 |
| [112](../results/columns/coatHighN112P3-lu.csv.gz) | 4,248 | 4 | H | 4 | 436 | 436 | 436 | 361 | 0 | 0 | 1.782e-10 | 1.703e-10 |
| [116](../results/columns/coatHighN116P3-lu.csv.gz) | 4,392 | 4 | H | 4 | 361 | 361 | 361 | 361 | 0 | 0 | 9.858e-11 | 1.46e-10 |
| [119](../results/columns/coatHighN119P3-lu.csv.gz) | 4,500 | 4 | H | 4 | 383 | 383 | 383 | 361 | 0 | 0 | 1.094e-10 | 1.289e-10 |
| [120](../results/columns/coatHighP3-lu.csv.gz) | 4,536 | 4 | H | 4 | 510 | 510 | 510 | 500 | 0 | 0 | 2.287e-10 | 1.801e-10 |
| [120](../results/columns/coatHighP3t1-lu.csv.gz) | 4,536 | 1 | H | 4 | 510 | 510 | 510 | 500 | 0 | 0 | 2.289e-10 | 1.801e-10 |

## coatSkew

| Count | Unknowns | Threads | Factor | QR calls | W off | W auto | W support | T support | New | Cleared | W peak F | T peak F |
|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [24](../results/columns/coatSkewN24P3-lu.csv.gz) | 978 | 4 | Tile | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1.361e-12 | 1.361e-12 |
| [32](../results/columns/coatSkewN32P3-lu.csv.gz) | 1,269 | 4 | H | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 7.143e-13 | 2.888e-13 |
| [40](../results/columns/coatSkewN40P3-lu.csv.gz) | 1,566 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5.909e-12 | 1.508e-12 |
| [48](../results/columns/coatSkewN48P3-lu.csv.gz) | 1,857 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2.575e-12 | 1.449e-12 |
| [56](../results/columns/coatSkewN56P3-lu.csv.gz) | 2,160 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2.612e-12 | 1.962e-12 |
| [64](../results/columns/coatSkewN64P3-lu.csv.gz) | 2,454 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1.375e-11 | 1.768e-12 |
| [72](../results/columns/coatSkewN72P3-lu.csv.gz) | 2,748 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1.088e-11 | 1.331e-12 |
| [80](../results/columns/coatSkewN80P3-lu.csv.gz) | 3,042 | 4 | H | 4 | 0 | 1 | 0 | 0 | 0 | 1 | 7.424e-12 | 2.115e-12 |
| [88](../results/columns/coatSkewN88P3-lu.csv.gz) | 3,336 | 4 | H | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5.913e-12 | 1.982e-12 |
| [96](../results/columns/coatSkewN96P3-lu.csv.gz) | 3,624 | 4 | H | 4 | 0 | 26 | 0 | 0 | 0 | 26 | 3.55e-12 | 2.133e-12 |
| [104](../results/columns/coatSkewN104P3-lu.csv.gz) | 3,915 | 4 | H | 4 | 0 | 32 | 0 | 0 | 0 | 32 | 9.19e-12 | 2.027e-12 |
| [112](../results/columns/coatSkewN112P3-lu.csv.gz) | 4,209 | 4 | H | 4 | 0 | 126 | 0 | 0 | 0 | 126 | 7.444e-12 | 1.31e-12 |
| [116](../results/columns/coatSkewN116P3-lu.csv.gz) | 4,356 | 4 | H | 4 | 0 | 237 | 0 | 0 | 0 | 237 | 7.727e-12 | 1.808e-12 |
| [119](../results/columns/coatSkewN119P3-lu.csv.gz) | 4,464 | 4 | H | 4 | 0 | 261 | 0 | 0 | 0 | 261 | 8.835e-12 | 1.18e-12 |
| [120](../results/columns/coatSkewP3-lu.csv.gz) | 4,500 | 4 | H | 4 | 103 | 279 | 103 | 0 | 0 | 176 | 6.577e-11 | 2.141e-12 |
| [120](../results/columns/coatSkewP3t1-lu.csv.gz) | 4,500 | 1 | H | 4 | 103 | 279 | 103 | 0 | 0 | 176 | 6.581e-11 | 2.099e-12 |
