# Memory cost of changes in far interactions

[Analysis](../STORAGE.md) · [Bytes and request counts](../results/interaction_lists/ledger.csv) · [Rank calibration](../results/interaction_lists/levels.csv) · [Individual blocks](../results/interaction_lists/waves.csv.gz) · [Paired changes](../results/interaction_lists/changes.csv)

Every comparison fixes support QR and starts with the standard fit. Airfoil labels give GHz and thread count. Switch1 and switch4 use the original large coating at the two budgets. The table adds storage across both polarizations and counts shared geometry requests once. Memory is in MiB. All captures reproduce the corresponding solution and field hashes.

Exact counts include all dense far lists. The cap column counts blocks changing to exact storage because a directly evaluated list exceeded the local SVD size cap. The adjacent change column is the net storage change for those blocks only. A block that stays dense in both fits contributes zero there. Changes in rank and other route changes explain the rest. The final column counts only the requests attributed to far lists.

| Input | Fit B | Far lists | Dense A → B | New via cap | Change via cap | Dense change | Factored change | Operator A → B | Total change | Far requests change |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air1t4 | w-qr | 56 | 4 → 4 | 0 | +0.00 | +0.00 | +2.90 | 93.33 → 96.23 | +2.90 | -197,635 |
| air2t4 | w-qr | 102 | 2 → 2 | 0 | +0.00 | +0.00 | +6.89 | 220.41 → 227.30 | +6.89 | +726,384 |
| air3t4 | w-qr | 230 | 0 → 0 | 0 | +0.00 | +0.00 | +17.98 | 338.39 → 356.36 | +17.98 | +3,069,884 |
| air4t4 | w-qr | 224 | 0 → 0 | 0 | +0.00 | +0.00 | +24.00 | 518.04 → 542.04 | +24.00 | +4,030,593 |
| air5t4 | w-qr | 478 | 0 → 0 | 0 | +0.00 | +0.00 | -9.09 | 620.18 → 611.09 | -9.09 | -3,231,651 |
| air6t4 | w-qr | 496 | 2 → 64 | 62 | +267.19 | +315.01 | -2.12 | 719.89 → 1032.77 | +312.89 | +12,902,695 |
| air7t4 | w-qr | 496 | 0 → 2 | 2 | +6.71 | +8.89 | +40.31 | 929.29 → 978.49 | +49.20 | +2,126,042 |
| air8t4 | w-qr | 488 | 0 → 4 | 4 | +13.92 | +15.41 | +28.76 | 1095.98 → 1140.15 | +44.17 | -191,228 |
| air9t4 | w-qr | 994 | 4 → 10 | 6 | +39.44 | +44.09 | +20.52 | 1267.54 → 1332.14 | +64.61 | +49,697 |
| air10t4 | w-qr | 1004 | 0 → 2 | 2 | +10.97 | +12.02 | +75.40 | 1355.30 → 1442.72 | +87.42 | +6,646,471 |
| switch1 | t-qr | 112 | 0 → 0 | 0 | +0.00 | +0.00 | +29.22 | 248.31 → 277.52 | +29.22 | +9,372,323 |
| switch1 | w-qr | 112 | 0 → 0 | 0 | +0.00 | +0.00 | +3.90 | 248.31 → 252.21 | +3.90 | +550,141 |
| switch4 | t-qr | 112 | 0 → 0 | 0 | +0.00 | +0.00 | +29.22 | 248.31 → 277.52 | +29.22 | +9,372,323 |
| switch4 | w-qr | 112 | 0 → 0 | 0 | +0.00 | +0.00 | +3.90 | 248.31 → 252.21 | +3.90 | +550,141 |
