# Repeating the six smaller coating cases

[Interpretation](../COUNTEREXAMPLES.md) · [Per-gate counts](../results/boundary.csv) · [Fingerprints](../results/boundary_repeat.csv) · [All grids](p3-grid.md)

Six subdivision counts were selected after finding failures in the first scan. Each repeat uses a fresh standard-potential P3 mesh and material snapshot, 1 GHz, batches of 256 and 105 and a new independent dense LU. Each triplet is in **standard / tight / weighted** order and counts columns exceeding any limit out of 722. All comparison factors are H-matrices. Both polarizations contribute. Each grid links all nine runs and individual angles.

| Per side | Threads | Unknowns | Off | Ordinary | Support | Weighted QR new / cleared | Tight QR new / cleared | New vs standard ordinary using weighted support |
|---:|---:|---:|---|---|---|---:|---:|---:|
| [44](../results/columns/limit44t1-lu.csv.gz) | 1 | 1,728 | 722 / 84 / 33 | 722 / 84 / 33 | 722 / 84 / 33 | 0 / 0 | 0 / 0 | 0 |
| [44](../results/columns/limit44t4-lu.csv.gz) | 4 | 1,728 | 722 / 85 / 33 | 722 / 85 / 33 | 722 / 85 / 33 | 0 / 0 | 0 / 0 | 0 |
| [50](../results/columns/limit50t1-lu.csv.gz) | 1 | 1,944 | 722 / 0 / 111 | 722 / 0 / 118 | 722 / 0 / 111 | 1 / 8 | 0 / 0 | 0 |
| [50](../results/columns/limit50t4-lu.csv.gz) | 4 | 1,944 | 722 / 0 / 111 | 722 / 0 / 117 | 722 / 0 / 111 | 1 / 7 | 0 / 0 | 0 |
| [51](../results/columns/limit51t1-lu.csv.gz) | 1 | 1,980 | 722 / 12 / 0 | 722 / 6 / 0 | 722 / 12 / 0 | 0 / 0 | 6 / 0 | 0 |
| [51](../results/columns/limit51t4-lu.csv.gz) | 4 | 1,980 | 722 / 12 / 0 | 722 / 6 / 0 | 722 / 12 / 0 | 0 / 0 | 6 / 0 | 0 |
| [54](../results/columns/limit54t1-lu.csv.gz) | 1 | 2,088 | 722 / 125 / 0 | 722 / 127 / 0 | 722 / 125 / 0 | 0 / 0 | 1 / 3 | 0 |
| [54](../results/columns/limit54t4-lu.csv.gz) | 4 | 2,088 | 722 / 125 / 0 | 722 / 127 / 0 | 722 / 125 / 0 | 0 / 0 | 1 / 3 | 0 |
| [55](../results/columns/limit55t1-lu.csv.gz) | 1 | 2,148 | 722 / 46 / 414 | 722 / 52 / 436 | 722 / 46 / 414 | 4 / 26 | 0 / 6 | 0 |
| [55](../results/columns/limit55t4-lu.csv.gz) | 4 | 2,148 | 722 / 46 / 414 | 722 / 52 / 436 | 722 / 46 / 414 | 4 / 26 | 0 / 6 | 0 |
| [56](../results/columns/limit56t1-lu.csv.gz) | 1 | 2,184 | 722 / 28 / 48 | 722 / 19 / 46 | 722 / 28 / 48 | 2 / 0 | 14 / 5 | 0 |
| [56](../results/columns/limit56t4-lu.csv.gz) | 4 | 2,184 | 722 / 28 / 50 | 722 / 19 / 45 | 722 / 28 / 50 | 5 / 0 | 14 / 5 | 0 |

New and cleared compare matching angle and polarization positions. The QR columns hold the operator fit fixed. The last column changes both the operator fit and QR. A control that already misses every column cannot acquire another failed column, even if individual errors get worse.

The earlier scan supplied 39 matching reference or candidate runs. Of these, 39 match all four solution batches and the full field digest at the original budget. Different budgets have their own independently assembled reference. These are intentionally difficult neighboring grids. Their miss counts are unsuitable for estimating the prevalence of failures on unrelated targets.
