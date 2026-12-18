# Limits of automatic fit selection

[Report](../README.md) · [Method](../METHOD.md) · [All matched requests](../results/fit_limits.csv) · [Group counts](../results/fit_limits_summary.csv)

Each row below counts complete matched requests for the weighted and tight fits with the support switch enabled. A pass requires all 722 columns to meet all three limits. Active means at least one reduced QR call in each run. Group rows overlap. Repeated thread budgets, angle permutations and confirmation runs contribute separately. Counts describe this deliberately difficult collection and have no population interpretation.

| Group | Requests | Weighted pass | Tight pass | Neither passes | Losses both ways |
|---|---:|---:|---:|---:|---:|
| All matched requests | 162 | 122 | 133 | 23 | 13 |
| Tiled backend | 8 | 8 | 8 | 0 | 0 |
| Both executed on an H-matrix | 154 | 114 | 125 | 23 | 13 |
| Original six, both budgets | 12 | 12 | 12 | 0 | 0 |
| Lower-level 361 stress | 2 | 2 | 2 | 0 | 0 |
| P1, public H-matrix, both active | 70 | 61 | 70 | 0 | 0 |
| P2, public H-matrix, both active | 6 | 5 | 6 | 0 | 0 |
| P3, public H-matrix, both active | 76 | 46 | 47 | 23 | 13 |

Losses both ways means each fit fails at least one column that passes with the other fit on the same input. The following comparison counts failed columns, using one count per incident angle and polarization even when several limits fail. The better whole fit is a hindsight lower bound obtained by taking the smaller total failure count for each request. Shared misses count the intersection of the two sets. No solver selected a fit from the audit and no solutions were combined.

| Group | Columns | Weighted misses | Tight misses | Better whole fit | Shared misses | Only weighted fails | Only tight fails |
|---|---:|---:|---:|---:|---:|---:|---:|
| All matched requests | 116,964 | 8,881 | 5,895 | 4,442 | 3,942 | 4,939 | 1,953 |
| Tiled backend | 5,776 | 0 | 0 | 0 | 0 | 0 | 0 |
| Both executed on an H-matrix | 111,188 | 8,881 | 5,895 | 4,442 | 3,942 | 4,939 | 1,953 |
| Original six, both budgets | 8,664 | 0 | 0 | 0 | 0 | 0 | 0 |
| Lower-level 361 stress | 1,444 | 0 | 0 | 0 | 0 | 0 | 0 |
| P1, public H-matrix, both active | 50,540 | 1,187 | 0 | 0 | 0 | 1,187 | 0 |
| P2, public H-matrix, both active | 4,332 | 361 | 0 | 0 | 0 | 361 | 0 |
| P3, public H-matrix, both active | 54,872 | 7,333 | 5,895 | 4,442 | 3,942 | 3,391 | 1,953 |

## What internal checks can miss

All fit calls below passed the product quality gate. Hidden counts are failures of any dense criterion despite both retained residual contributions being within their limits, evaluated with the dense denominators. Field alone means that the dense physical and equilibrated checks both passed. These categories can overlap. The normalized retained terms are an offline calculation distinct from the solver’s row sample.

| Group | Weighted hidden | Tight hidden | Weighted field alone | Tight field alone |
|---|---:|---:|---:|---:|
| All matched requests | 8,881 | 5,895 | 2,278 | 1,292 |
| Tiled backend | 0 | 0 | 0 | 0 |
| Both executed on an H-matrix | 8,881 | 5,895 | 2,278 | 1,292 |
| Original six, both budgets | 0 | 0 | 0 | 0 |
| Lower-level 361 stress | 0 | 0 | 0 | 0 |
| P1, public H-matrix, both active | 1,187 | 0 | 287 | 0 |
| P2, public H-matrix, both active | 361 | 0 | 0 | 0 |
| P3, public H-matrix, both active | 7,333 | 5,895 | 1,991 | 1,292 |

## Requests with at least one failing fit

| Reference | Degree | Threads | GHz | Weighted misses | Tight misses | Both | Only weighted fails | Only tight fails |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [again56t1-lu](../results/columns/again56t1-lu.csv.gz) | 3 | 1 | 1.0 | 48 | 28 | 0 | 48 | 28 |
| [again56t4-lu](../results/columns/again56t4-lu.csv.gz) | 3 | 4 | 1.0 | 50 | 28 | 0 | 50 | 28 |
| [coatHighN104P3-lu](../results/columns/coatHighN104P3-lu.csv.gz) | 3 | 4 | 1.0 | 530 | 361 | 361 | 169 | 0 |
| [coatHighN112P3-lu](../results/columns/coatHighN112P3-lu.csv.gz) | 3 | 4 | 1.0 | 436 | 361 | 361 | 75 | 0 |
| [coatHighN116P3-lu](../results/columns/coatHighN116P3-lu.csv.gz) | 3 | 4 | 1.0 | 361 | 361 | 361 | 0 | 0 |
| [coatHighN119P3-lu](../results/columns/coatHighN119P3-lu.csv.gz) | 3 | 4 | 1.0 | 383 | 361 | 361 | 22 | 0 |
| [coatHighN44P3-lu](../results/columns/coatHighN44P3-lu.csv.gz) | 3 | 4 | 1.0 | 33 | 85 | 0 | 33 | 85 |
| [coatHighN50P3-lu](../results/columns/coatHighN50P3-lu.csv.gz) | 3 | 4 | 1.0 | 111 | 0 | 0 | 111 | 0 |
| [coatHighN51P3-lu](../results/columns/coatHighN51P3-lu.csv.gz) | 3 | 4 | 1.0 | 0 | 12 | 0 | 0 | 12 |
| [coatHighN54P3-lu](../results/columns/coatHighN54P3-lu.csv.gz) | 3 | 4 | 1.0 | 0 | 125 | 0 | 0 | 125 |
| [coatHighN55P3-lu](../results/columns/coatHighN55P3-lu.csv.gz) | 3 | 4 | 1.0 | 414 | 46 | 46 | 368 | 0 |
| [coatHighN56P3-lu](../results/columns/coatHighN56P3-lu.csv.gz) | 3 | 4 | 1.0 | 50 | 28 | 0 | 50 | 28 |
| [coatHighN64P3-lu](../results/columns/coatHighN64P3-lu.csv.gz) | 3 | 4 | 1.0 | 73 | 323 | 73 | 0 | 250 |
| [coatHighN72P3-lu](../results/columns/coatHighN72P3-lu.csv.gz) | 3 | 4 | 1.0 | 40 | 293 | 4 | 36 | 289 |
| [coatHighN80P3-lu](../results/columns/coatHighN80P3-lu.csv.gz) | 3 | 4 | 1.0 | 361 | 604 | 275 | 86 | 329 |
| [coatHighN88P3-lu](../results/columns/coatHighN88P3-lu.csv.gz) | 3 | 4 | 1.0 | 425 | 566 | 395 | 30 | 171 |
| [coatHighN96P3-lu](../results/columns/coatHighN96P3-lu.csv.gz) | 3 | 4 | 1.0 | 361 | 361 | 361 | 0 | 0 |
| [coatHighP3-lu](../results/columns/coatHighP3-lu.csv.gz) | 3 | 4 | 1.0 | 510 | 500 | 445 | 65 | 55 |
| [coatHighP3t1-lu](../results/columns/coatHighP3t1-lu.csv.gz) | 3 | 1 | 1.0 | 510 | 500 | 446 | 64 | 54 |
| [coatSkewHighf1350-lu](../results/columns/coatSkewHighf1350-lu.csv.gz) | 1 | 4 | 1.35 | 123 | 0 | 0 | 123 | 0 |
| [coatSkewP3-lu](../results/columns/coatSkewP3-lu.csv.gz) | 3 | 4 | 1.0 | 103 | 0 | 0 | 103 | 0 |
| [coatSkewP3t1-lu](../results/columns/coatSkewP3t1-lu.csv.gz) | 3 | 1 | 1.0 | 103 | 0 | 0 | 103 | 0 |
| [dense640-lu](../results/columns/dense640-lu.csv.gz) | 1 | 4 | 1.0 | 21 | 0 | 0 | 21 | 0 |
| [dense800-lu](../results/columns/dense800-lu.csv.gz) | 1 | 4 | 1.0 | 361 | 0 | 0 | 361 | 0 |
| [dense960-lu](../results/columns/dense960-lu.csv.gz) | 1 | 4 | 1.0 | 361 | 0 | 0 | 361 | 0 |
| [field1340t4-lu](../results/columns/field1340t4-lu.csv.gz) | 1 | 4 | 1.34 | 41 | 0 | 0 | 41 | 0 |
| [field1350t1-lu](../results/columns/field1350t1-lu.csv.gz) | 1 | 1 | 1.35 | 123 | 0 | 0 | 123 | 0 |
| [largeP2-lu](../results/columns/largeP2-lu.csv.gz) | 2 | 4 | 1.0 | 361 | 0 | 0 | 361 | 0 |
| [largeP3-lu](../results/columns/largeP3-lu.csv.gz) | 3 | 4 | 1.0 | 495 | 361 | 361 | 134 | 0 |
| [limit44t1-lu](../results/columns/limit44t1-lu.csv.gz) | 3 | 1 | 1.0 | 33 | 84 | 0 | 33 | 84 |
| [limit44t4-lu](../results/columns/limit44t4-lu.csv.gz) | 3 | 4 | 1.0 | 33 | 85 | 0 | 33 | 85 |
| [limit50t1-lu](../results/columns/limit50t1-lu.csv.gz) | 3 | 1 | 1.0 | 111 | 0 | 0 | 111 | 0 |
| [limit50t4-lu](../results/columns/limit50t4-lu.csv.gz) | 3 | 4 | 1.0 | 111 | 0 | 0 | 111 | 0 |
| [limit51t1-lu](../results/columns/limit51t1-lu.csv.gz) | 3 | 1 | 1.0 | 0 | 12 | 0 | 0 | 12 |
| [limit51t4-lu](../results/columns/limit51t4-lu.csv.gz) | 3 | 4 | 1.0 | 0 | 12 | 0 | 0 | 12 |
| [limit54t1-lu](../results/columns/limit54t1-lu.csv.gz) | 3 | 1 | 1.0 | 0 | 125 | 0 | 0 | 125 |
| [limit54t4-lu](../results/columns/limit54t4-lu.csv.gz) | 3 | 4 | 1.0 | 0 | 125 | 0 | 0 | 125 |
| [limit55t1-lu](../results/columns/limit55t1-lu.csv.gz) | 3 | 1 | 1.0 | 414 | 46 | 46 | 368 | 0 |
| [limit55t4-lu](../results/columns/limit55t4-lu.csv.gz) | 3 | 4 | 1.0 | 414 | 46 | 46 | 368 | 0 |
| [limit56t1-lu](../results/columns/limit56t1-lu.csv.gz) | 3 | 1 | 1.0 | 48 | 28 | 0 | 48 | 28 |
| [limit56t4-lu](../results/columns/limit56t4-lu.csv.gz) | 3 | 4 | 1.0 | 50 | 28 | 0 | 50 | 28 |
| [near620t4-lu](../results/columns/near620t4-lu.csv.gz) | 1 | 4 | 1.0 | 46 | 0 | 0 | 46 | 0 |
| [near640t1-lu](../results/columns/near640t1-lu.csv.gz) | 1 | 1 | 1.0 | 21 | 0 | 0 | 21 | 0 |
| [near660t4-lu](../results/columns/near660t4-lu.csv.gz) | 1 | 4 | 1.0 | 90 | 0 | 0 | 90 | 0 |
| [p3c190-lu](../results/columns/p3c190-lu.csv.gz) | 3 | 4 | 1.0 | 361 | 0 | 0 | 361 | 0 |
| [p3c250-lu](../results/columns/p3c250-lu.csv.gz) | 3 | 4 | 1.0 | 361 | 0 | 0 | 361 | 0 |
