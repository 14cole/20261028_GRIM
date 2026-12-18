# Reduced angular trials

[Report](../README.md) · [Reproduction](../REPRODUCE.md) · [Cases](../results/subsets/accuracy.csv) · [Selected witnesses](witnesses.md)

Every run has a fresh identical-mesh LU comparison. P and E use all system rows. F short uses the maximum dense field within the short sweep. F parent uses the original 361-direction reference peak as denominator and the short LU at that angle. Both channels are included. The reduction does not change limits. An isolated angle uses a direct solve even if the setting selects angular compression.


## active

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [activecoatSkewP3n190-w-auto](../results/subsets/columns/activecoatSkewP3n190-lu.csv.gz) | 190..221 | 32 | 32 | 2 | 0 | 32 / 28 / 0 | 0 | 1.59e-12 |
| [activecoatSkewP3n190-w-qr](../results/subsets/columns/activecoatSkewP3n190-lu.csv.gz) | 190..221 | 32 | 32 | 2 | 2 | 32 / 0 / 0 | 0 | 8.95e-13 |
| [activecoatSkewP3n190-t-qr](../results/subsets/columns/activecoatSkewP3n190-lu.csv.gz) | 190..221 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 6.14e-13 |
| [activecoatHighP3n0-t-auto](../results/subsets/columns/activecoatHighP3n0-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 0 | 0 / 32 / 58 | 54 | 1.6e-12 |
| [activecoatHighP3n0-t-qr](../results/subsets/columns/activecoatHighP3n0-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 58 | 54 | 1.6e-12 |
| [activecoatHighP3n0-w-qr](../results/subsets/columns/activecoatHighP3n0-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.81e-12 |
| [activecoatHighP3n168-t-auto](../results/subsets/columns/activecoatHighP3n168-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 0 | 0 / 32 / 61 | 61 | 1.57e-12 |
| [activecoatHighP3n168-t-qr](../results/subsets/columns/activecoatHighP3n168-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 64 | 64 | 1.57e-12 |
| [activecoatHighP3n168-w-qr](../results/subsets/columns/activecoatHighP3n168-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 32 | 32 | 1.78e-12 |
| [activecoatHighP3n198-t-auto](../results/subsets/columns/activecoatHighP3n198-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 0 | 0 / 32 / 31 | 28 | 1.73e-12 |
| [activecoatHighP3n198-t-qr](../results/subsets/columns/activecoatHighP3n198-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 2 | 0 / 32 / 33 | 31 | 1.72e-12 |
| [activecoatHighP3n198-w-qr](../results/subsets/columns/activecoatHighP3n198-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 2 | 0 / 32 / 6 | 6 | 1.84e-12 |
| [activecoatHighP3n256-t-auto](../results/subsets/columns/activecoatHighP3n256-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 0 | 0 / 32 / 56 | 50 | 1.86e-12 |
| [activecoatHighP3n256-t-qr](../results/subsets/columns/activecoatHighP3n256-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 2 | 0 / 32 / 60 | 54 | 1.8e-12 |
| [activecoatHighP3n256-w-qr](../results/subsets/columns/activecoatHighP3n256-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 2 | 0 / 32 / 32 | 32 | 2.01e-12 |
| [activecoatHighP3n329-t-auto](../results/subsets/columns/activecoatHighP3n329-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 0 | 0 / 32 / 37 | 32 | 1.55e-12 |
| [activecoatHighP3n329-t-qr](../results/subsets/columns/activecoatHighP3n329-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 2 | 0 / 32 / 36 | 31 | 1.51e-12 |
| [activecoatHighP3n329-w-qr](../results/subsets/columns/activecoatHighP3n329-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 2 | 0 / 32 / 31 | 28 | 1.83e-12 |
| [activecoatHighP2n164-s-auto](../results/subsets/columns/activecoatHighP2n164-lu.csv.gz) | 164..195 | 32 | 32 | 2 | 0 | 0 / 64 / 48 | 48 | 9.08e-12 |
| [activecoatHighP2n164-s-qr](../results/subsets/columns/activecoatHighP2n164-lu.csv.gz) | 164..195 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 9.08e-12 |
| [activecoatHighP2n176-s-auto](../results/subsets/columns/activecoatHighP2n176-lu.csv.gz) | 176..207 | 32 | 32 | 2 | 0 | 0 / 64 / 47 | 47 | 8.69e-12 |
| [activecoatHighP2n176-s-qr](../results/subsets/columns/activecoatHighP2n176-lu.csv.gz) | 176..207 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 8.67e-12 |
| [activecoatHighP2n180-s-auto](../results/subsets/columns/activecoatHighP2n180-lu.csv.gz) | 180..211 | 32 | 32 | 2 | 0 | 0 / 64 / 50 | 50 | 8.52e-12 |
| [activecoatHighP2n180-s-qr](../results/subsets/columns/activecoatHighP2n180-lu.csv.gz) | 180..211 | 32 | 32 | 2 | 2 | 0 / 64 / 50 | 50 | 8.52e-12 |
| [activecoatSkewHighf1350n240-w-auto](../results/subsets/columns/activecoatSkewHighf1350n240-lu.csv.gz) | 240..271 | 32 | 32 | 2 | 0 | 0 / 0 / 32 | 32 | 4.61e-13 |
| [activecoatSkewHighf1350n240-w-qr](../results/subsets/columns/activecoatSkewHighf1350n240-lu.csv.gz) | 240..271 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 4.56e-13 |
| [activecoatSkewHighf1350n240-t-qr](../results/subsets/columns/activecoatSkewHighf1350n240-lu.csv.gz) | 240..271 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 6.85e-13 |
| [activecoatHighP2until256-s-auto](../results/subsets/columns/activecoatHighP2until256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 0 | 0 / 512 / 314 | 314 | 9.64e-12 |
| [activecoatHighP2until256-s-qr](../results/subsets/columns/activecoatHighP2until256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 2 | 0 / 512 / 314 | 314 | 9.64e-12 |
| [activecoatHighP3until256-t-auto](../results/subsets/columns/activecoatHighP3until256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 0 | 0 / 256 / 186 | 186 | 1.84e-12 |
| [activecoatHighP3until256-t-qr](../results/subsets/columns/activecoatHighP3until256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 2 | 0 / 256 / 185 | 185 | 1.8e-12 |
| [activecoatHighP3until347-t-auto](../results/subsets/columns/activecoatHighP3until347-lu.csv.gz) | 0..346 | 347 | 256 | 4 | 0 | 0 / 347 / 248 | 248 | 1.84e-12 |
| [activecoatHighP3until347-t-qr](../results/subsets/columns/activecoatHighP3until347-lu.csv.gz) | 0..346 | 347 | 256 | 4 | 4 | 0 / 347 / 247 | 247 | 1.8e-12 |
| [oneTightHigh180-t-off](../results/subsets/columns/oneTightHigh180-lu.csv.gz) | 180 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.51e-12 |
| [oneTightHigh180-t-qr](../results/subsets/columns/oneTightHigh180-lu.csv.gz) | 180 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.51e-12 |
| [oneTightHigh180-w-qr](../results/subsets/columns/oneTightHigh180-lu.csv.gz) | 180 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.75e-12 |
| [oneTightHigh345-t-off](../results/subsets/columns/oneTightHigh345-lu.csv.gz) | 345 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.49e-12 |
| [oneTightHigh345-t-qr](../results/subsets/columns/oneTightHigh345-lu.csv.gz) | 345 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.49e-12 |
| [oneTightHigh345-w-qr](../results/subsets/columns/oneTightHigh345-lu.csv.gz) | 345 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.8e-12 |

## boundaryWindows

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [searchlimit50t1wa136w27-w-auto](../results/subsets/columns/searchlimit50t1wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 0 | 0 / 0 / 4 | 2 | 8.47e-13 |
| [searchlimit50t1wa136w27-w-qr](../results/subsets/columns/searchlimit50t1wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 4 | 0 / 0 / 6 | 4 | 8.36e-13 |
| [searchlimit50t4wa136w27-w-auto](../results/subsets/columns/searchlimit50t4wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 0 | 0 / 0 / 4 | 2 | 8.47e-13 |
| [searchlimit50t4wa136w27-w-qr](../results/subsets/columns/searchlimit50t4wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 4 | 0 / 0 / 6 | 4 | 8.36e-13 |
| [searchlimit51t1ta2w31-t-auto](../results/subsets/columns/searchlimit51t1ta2w31-lu.csv.gz) | 2..33 | 32 | 31 | 2 | 0 | 0 / 0 / 8 | 7 | 8.8e-13 |
| [searchlimit51t1ta2w31-t-qr](../results/subsets/columns/searchlimit51t1ta2w31-lu.csv.gz) | 2..33 | 32 | 31 | 2 | 2 | 0 / 0 / 12 | 12 | 8.81e-13 |
| [searchlimit51t4ta2w31-t-auto](../results/subsets/columns/searchlimit51t4ta2w31-lu.csv.gz) | 2..33 | 32 | 31 | 2 | 0 | 0 / 0 / 8 | 7 | 8.8e-13 |
| [searchlimit51t4ta2w31-t-qr](../results/subsets/columns/searchlimit51t4ta2w31-lu.csv.gz) | 2..33 | 32 | 31 | 2 | 2 | 0 / 0 / 12 | 12 | 8.81e-13 |
| [searchlimit55t1sa197w28-s-auto](../results/subsets/columns/searchlimit55t1sa197w28-lu.csv.gz) | 197..228 | 32 | 28 | 4 | 0 | 0 / 64 / 19 | 19 | 8.14e-12 |
| [searchlimit55t1sa197w28-s-qr](../results/subsets/columns/searchlimit55t1sa197w28-lu.csv.gz) | 197..228 | 32 | 28 | 4 | 4 | 0 / 64 / 20 | 20 | 8.16e-12 |
| [searchlimit55t1wa68w27-w-auto](../results/subsets/columns/searchlimit55t1wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 0 | 0 / 16 / 45 | 29 | 1.04e-12 |
| [searchlimit55t1wa68w27-w-qr](../results/subsets/columns/searchlimit55t1wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 4 | 0 / 19 / 48 | 32 | 1e-12 |
| [searchlimit55t4sa197w28-s-auto](../results/subsets/columns/searchlimit55t4sa197w28-lu.csv.gz) | 197..228 | 32 | 28 | 4 | 0 | 0 / 64 / 19 | 19 | 8.14e-12 |
| [searchlimit55t4sa197w28-s-qr](../results/subsets/columns/searchlimit55t4sa197w28-lu.csv.gz) | 197..228 | 32 | 28 | 4 | 4 | 0 / 64 / 20 | 20 | 8.16e-12 |
| [searchlimit55t4wa68w27-w-auto](../results/subsets/columns/searchlimit55t4wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 0 | 0 / 16 / 45 | 29 | 1.04e-12 |
| [searchlimit55t4wa68w27-w-qr](../results/subsets/columns/searchlimit55t4wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 4 | 0 / 19 / 48 | 32 | 1e-12 |
| [searchlimit56t1ta187w30-t-auto](../results/subsets/columns/searchlimit56t1ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 0 | 0 / 0 / 0 | 0 | 9.94e-13 |
| [searchlimit56t1ta187w30-t-qr](../results/subsets/columns/searchlimit56t1ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 2 | 0 / 0 / 20 | 19 | 9.45e-13 |
| [searchlimit56t1wa219w29-w-auto](../results/subsets/columns/searchlimit56t1wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 0 | 0 / 0 / 25 | 11 | 9.25e-13 |
| [searchlimit56t1wa219w29-w-qr](../results/subsets/columns/searchlimit56t1wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 4 | 0 / 0 / 32 | 30 | 9.14e-13 |
| [searchlimit56t4ta187w30-t-auto](../results/subsets/columns/searchlimit56t4ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 0 | 0 / 0 / 0 | 0 | 9.94e-13 |
| [searchlimit56t4ta187w30-t-qr](../results/subsets/columns/searchlimit56t4ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 2 | 0 / 0 / 20 | 19 | 9.45e-13 |
| [searchlimit56t4wa219w29-w-auto](../results/subsets/columns/searchlimit56t4wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 0 | 0 / 0 / 25 | 11 | 9.25e-13 |
| [searchlimit56t4wa219w29-w-qr](../results/subsets/columns/searchlimit56t4wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 4 | 0 / 0 / 32 | 30 | 9.14e-13 |

## coarseWindows

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [searchagain56t1ta187w30-t-auto](../results/subsets/columns/searchagain56t1ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 0 | 0 / 0 / 0 | 0 | 9.94e-13 |
| [searchagain56t1ta187w30-t-qr](../results/subsets/columns/searchagain56t1ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 2 | 0 / 0 / 20 | 19 | 9.45e-13 |
| [searchagain56t1wa219w29-w-auto](../results/subsets/columns/searchagain56t1wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 0 | 0 / 0 / 25 | 11 | 9.25e-13 |
| [searchagain56t1wa219w29-w-qr](../results/subsets/columns/searchagain56t1wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 4 | 0 / 0 / 32 | 30 | 9.14e-13 |
| [searchagain56t1wa198w31-w-auto](../results/subsets/columns/searchagain56t1wa198w31-lu.csv.gz) | 198..229 | 32 | 31 | 2 | 0 | 0 / 0 / 10 | 4 | 9.57e-13 |
| [searchagain56t1wa198w31-w-qr](../results/subsets/columns/searchagain56t1wa198w31-lu.csv.gz) | 198..229 | 32 | 31 | 2 | 2 | 0 / 0 / 13 | 9 | 9.42e-13 |
| [searchagain56t4ta187w30-t-auto](../results/subsets/columns/searchagain56t4ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 0 | 0 / 0 / 0 | 0 | 9.94e-13 |
| [searchagain56t4ta187w30-t-qr](../results/subsets/columns/searchagain56t4ta187w30-lu.csv.gz) | 187..218 | 32 | 30 | 2 | 2 | 0 / 0 / 20 | 19 | 9.45e-13 |
| [searchagain56t4wa219w29-w-auto](../results/subsets/columns/searchagain56t4wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 0 | 0 / 0 / 25 | 11 | 9.25e-13 |
| [searchagain56t4wa219w29-w-qr](../results/subsets/columns/searchagain56t4wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 4 | 0 / 0 / 32 | 30 | 9.14e-13 |
| [searchcoatHighN112P3wa204w27-w-auto](../results/subsets/columns/searchcoatHighN112P3wa204w27-lu.csv.gz) | 204..235 | 32 | 27 | 4 | 0 | 0 / 32 / 6 | 6 | 1.96e-12 |
| [searchcoatHighN112P3wa204w27-w-qr](../results/subsets/columns/searchcoatHighN112P3wa204w27-lu.csv.gz) | 204..235 | 32 | 27 | 4 | 4 | 0 / 32 / 28 | 16 | 1.93e-12 |
| [searchcoatHighN50P3wa136w27-w-auto](../results/subsets/columns/searchcoatHighN50P3wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 0 | 0 / 0 / 4 | 2 | 8.47e-13 |
| [searchcoatHighN50P3wa136w27-w-qr](../results/subsets/columns/searchcoatHighN50P3wa136w27-lu.csv.gz) | 136..167 | 32 | 27 | 4 | 4 | 0 / 0 / 6 | 4 | 8.36e-13 |
| [searchcoatHighN55P3wa68w27-w-auto](../results/subsets/columns/searchcoatHighN55P3wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 0 | 0 / 16 / 45 | 29 | 1.04e-12 |
| [searchcoatHighN55P3wa68w27-w-qr](../results/subsets/columns/searchcoatHighN55P3wa68w27-lu.csv.gz) | 68..99 | 32 | 27 | 4 | 4 | 0 / 19 / 48 | 32 | 1e-12 |
| [searchcoatHighN56P3wa219w29-w-auto](../results/subsets/columns/searchcoatHighN56P3wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 0 | 0 / 0 / 25 | 11 | 9.25e-13 |
| [searchcoatHighN56P3wa219w29-w-qr](../results/subsets/columns/searchcoatHighN56P3wa219w29-lu.csv.gz) | 219..250 | 32 | 29 | 4 | 4 | 0 / 0 / 32 | 30 | 9.14e-13 |
| [searchcoatHighN56P3wa58w27-w-auto](../results/subsets/columns/searchcoatHighN56P3wa58w27-lu.csv.gz) | 58..89 | 32 | 27 | 4 | 0 | 0 / 0 / 0 | 0 | 9.61e-13 |
| [searchcoatHighN56P3wa58w27-w-qr](../results/subsets/columns/searchcoatHighN56P3wa58w27-lu.csv.gz) | 58..89 | 32 | 27 | 4 | 4 | 0 / 0 / 2 | 2 | 9.21e-13 |
| [searchcoatHighN56P3wa198w31-w-auto](../results/subsets/columns/searchcoatHighN56P3wa198w31-lu.csv.gz) | 198..229 | 32 | 31 | 2 | 0 | 0 / 0 / 10 | 4 | 9.57e-13 |
| [searchcoatHighN56P3wa198w31-w-qr](../results/subsets/columns/searchcoatHighN56P3wa198w31-lu.csv.gz) | 198..229 | 32 | 31 | 2 | 2 | 0 / 0 / 13 | 9 | 9.42e-13 |
| [searchcoatHighN56P3wa258w27-w-auto](../results/subsets/columns/searchcoatHighN56P3wa258w27-lu.csv.gz) | 258..289 | 32 | 27 | 4 | 0 | 0 / 0 / 6 | 6 | 9.58e-13 |
| [searchcoatHighN56P3wa258w27-w-qr](../results/subsets/columns/searchcoatHighN56P3wa258w27-lu.csv.gz) | 258..289 | 32 | 27 | 4 | 4 | 0 / 0 / 11 | 11 | 9.1e-13 |
| [searchcoatHighN80P3wa156w28-w-auto](../results/subsets/columns/searchcoatHighN80P3wa156w28-lu.csv.gz) | 156..187 | 32 | 28 | 4 | 0 | 0 / 32 / 5 | 5 | 1.39e-12 |
| [searchcoatHighN80P3wa156w28-w-qr](../results/subsets/columns/searchcoatHighN80P3wa156w28-lu.csv.gz) | 156..187 | 32 | 28 | 4 | 4 | 0 / 32 / 9 | 9 | 1.36e-12 |
| [searchcoatHighN88P3wa288w25-w-auto](../results/subsets/columns/searchcoatHighN88P3wa288w25-lu.csv.gz) | 288..319 | 32 | 25 | 4 | 0 | 0 / 32 / 20 | 19 | 1.66e-12 |
| [searchcoatHighN88P3wa288w25-w-qr](../results/subsets/columns/searchcoatHighN88P3wa288w25-lu.csv.gz) | 288..319 | 32 | 25 | 4 | 4 | 0 / 32 / 25 | 23 | 1.59e-12 |

## edges

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [edgeP2t4w32a165-s-auto](../results/subsets/columns/edgeP2t4w32a165-lu.csv.gz) | 165..196 | 32 | 32 | 2 | 0 | 0 / 64 / 48 | 48 | 9.06e-12 |
| [edgeP2t4w32a165-s-qr](../results/subsets/columns/edgeP2t4w32a165-lu.csv.gz) | 165..196 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 9.05e-12 |
| [edgeP2t4w32a168-s-auto](../results/subsets/columns/edgeP2t4w32a168-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 0 | 0 / 64 / 48 | 48 | 8.95e-12 |
| [edgeP2t4w32a168-s-qr](../results/subsets/columns/edgeP2t4w32a168-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 8.96e-12 |
| [edgeP2t4w32a171-s-auto](../results/subsets/columns/edgeP2t4w32a171-lu.csv.gz) | 171..202 | 32 | 32 | 2 | 0 | 0 / 64 / 49 | 49 | 8.84e-12 |
| [edgeP2t4w32a171-s-qr](../results/subsets/columns/edgeP2t4w32a171-lu.csv.gz) | 171..202 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 8.85e-12 |
| [edgeP2t4w32a175-s-auto](../results/subsets/columns/edgeP2t4w32a175-lu.csv.gz) | 175..206 | 32 | 32 | 2 | 0 | 0 / 64 / 50 | 50 | 8.71e-12 |
| [edgeP2t4w32a175-s-qr](../results/subsets/columns/edgeP2t4w32a175-lu.csv.gz) | 175..206 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 48 | 8.71e-12 |
| [edgeP2t4w32a181-s-auto](../results/subsets/columns/edgeP2t4w32a181-lu.csv.gz) | 181..212 | 32 | 32 | 2 | 0 | 0 / 64 / 51 | 51 | 8.49e-12 |
| [edgeP2t4w32a181-s-qr](../results/subsets/columns/edgeP2t4w32a181-lu.csv.gz) | 181..212 | 32 | 32 | 2 | 2 | 0 / 64 / 51 | 51 | 8.49e-12 |
| [edgeP2t4w32a184-s-auto](../results/subsets/columns/edgeP2t4w32a184-lu.csv.gz) | 184..215 | 32 | 32 | 2 | 0 | 0 / 64 / 55 | 55 | 8.37e-12 |
| [edgeP2t4w32a184-s-qr](../results/subsets/columns/edgeP2t4w32a184-lu.csv.gz) | 184..215 | 32 | 32 | 2 | 2 | 0 / 64 / 54 | 54 | 8.38e-12 |
| [edgeP2t4w28a168-s-auto](../results/subsets/columns/edgeP2t4w28a168-lu.csv.gz) | 168..199 | 32 | 28 | 4 | 0 | 0 / 64 / 49 | 49 | 8.94e-12 |
| [edgeP2t4w28a168-s-qr](../results/subsets/columns/edgeP2t4w28a168-lu.csv.gz) | 168..199 | 32 | 28 | 4 | 4 | 0 / 64 / 48 | 48 | 8.96e-12 |
| [edgeP2t4w28a170-s-auto](../results/subsets/columns/edgeP2t4w28a170-lu.csv.gz) | 170..201 | 32 | 28 | 4 | 0 | 0 / 64 / 46 | 46 | 8.88e-12 |
| [edgeP2t4w28a170-s-qr](../results/subsets/columns/edgeP2t4w28a170-lu.csv.gz) | 170..201 | 32 | 28 | 4 | 4 | 0 / 64 / 48 | 48 | 8.89e-12 |
| [edgeP2t4w28a175-s-auto](../results/subsets/columns/edgeP2t4w28a175-lu.csv.gz) | 175..206 | 32 | 28 | 4 | 0 | 0 / 64 / 47 | 47 | 8.71e-12 |
| [edgeP2t4w28a175-s-qr](../results/subsets/columns/edgeP2t4w28a175-lu.csv.gz) | 175..206 | 32 | 28 | 4 | 4 | 0 / 64 / 48 | 48 | 8.71e-12 |
| [edgeP2t4w28a180-s-auto](../results/subsets/columns/edgeP2t4w28a180-lu.csv.gz) | 180..211 | 32 | 28 | 4 | 0 | 0 / 64 / 52 | 52 | 8.52e-12 |
| [edgeP2t4w28a180-s-qr](../results/subsets/columns/edgeP2t4w28a180-lu.csv.gz) | 180..211 | 32 | 28 | 4 | 4 | 0 / 64 / 50 | 50 | 8.52e-12 |
| [edgeP3t4w32a185-t-auto](../results/subsets/columns/edgeP3t4w32a185-lu.csv.gz) | 185..216 | 32 | 32 | 2 | 0 | 0 / 32 / 62 | 57 | 1.66e-12 |
| [edgeP3t4w32a185-t-qr](../results/subsets/columns/edgeP3t4w32a185-lu.csv.gz) | 185..216 | 32 | 32 | 2 | 2 | 0 / 32 / 61 | 57 | 1.65e-12 |
| [edgeP3t4w32a187-t-auto](../results/subsets/columns/edgeP3t4w32a187-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 0 | 0 / 32 / 51 | 49 | 1.66e-12 |
| [edgeP3t4w32a187-t-qr](../results/subsets/columns/edgeP3t4w32a187-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 2 | 0 / 32 / 55 | 53 | 1.66e-12 |
| [edgeP3t4w32a191-t-auto](../results/subsets/columns/edgeP3t4w32a191-lu.csv.gz) | 191..222 | 32 | 32 | 2 | 0 | 0 / 32 / 45 | 44 | 1.68e-12 |
| [edgeP3t4w32a191-t-qr](../results/subsets/columns/edgeP3t4w32a191-lu.csv.gz) | 191..222 | 32 | 32 | 2 | 2 | 0 / 32 / 46 | 45 | 1.68e-12 |
| [edgeP3t4w32a324-t-auto](../results/subsets/columns/edgeP3t4w32a324-lu.csv.gz) | 324..355 | 32 | 32 | 2 | 0 | 0 / 32 / 25 | 23 | 1.53e-12 |
| [edgeP3t4w32a324-t-qr](../results/subsets/columns/edgeP3t4w32a324-lu.csv.gz) | 324..355 | 32 | 32 | 2 | 2 | 0 / 32 / 24 | 21 | 1.51e-12 |
| [edgeP3t4w32a326-t-auto](../results/subsets/columns/edgeP3t4w32a326-lu.csv.gz) | 326..357 | 32 | 32 | 2 | 0 | 0 / 32 / 28 | 25 | 1.54e-12 |
| [edgeP3t4w32a326-t-qr](../results/subsets/columns/edgeP3t4w32a326-lu.csv.gz) | 326..357 | 32 | 32 | 2 | 2 | 0 / 32 / 28 | 25 | 1.51e-12 |
| [edgeP3t1w32a183-t-auto](../results/subsets/columns/edgeP3t1w32a183-lu.csv.gz) | 183..214 | 32 | 32 | 2 | 0 | 0 / 32 / 61 | 58 | 1.65e-12 |
| [edgeP3t1w32a183-t-qr](../results/subsets/columns/edgeP3t1w32a183-lu.csv.gz) | 183..214 | 32 | 32 | 2 | 2 | 0 / 32 / 64 | 61 | 1.63e-12 |
| [edgeP3t1w32a185-t-auto](../results/subsets/columns/edgeP3t1w32a185-lu.csv.gz) | 185..216 | 32 | 32 | 2 | 0 | 0 / 32 / 62 | 57 | 1.66e-12 |
| [edgeP3t1w32a185-t-qr](../results/subsets/columns/edgeP3t1w32a185-lu.csv.gz) | 185..216 | 32 | 32 | 2 | 2 | 0 / 32 / 61 | 57 | 1.65e-12 |
| [edgeP3t1w32a187-t-auto](../results/subsets/columns/edgeP3t1w32a187-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 0 | 0 / 32 / 51 | 49 | 1.66e-12 |
| [edgeP3t1w32a187-t-qr](../results/subsets/columns/edgeP3t1w32a187-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 2 | 0 / 32 / 55 | 53 | 1.66e-12 |
| [edgeP3t1w32a191-t-auto](../results/subsets/columns/edgeP3t1w32a191-lu.csv.gz) | 191..222 | 32 | 32 | 2 | 0 | 0 / 32 / 45 | 44 | 1.68e-12 |
| [edgeP3t1w32a191-t-qr](../results/subsets/columns/edgeP3t1w32a191-lu.csv.gz) | 191..222 | 32 | 32 | 2 | 2 | 0 / 32 / 46 | 45 | 1.68e-12 |
| [edgeP3t1w32a324-t-auto](../results/subsets/columns/edgeP3t1w32a324-lu.csv.gz) | 324..355 | 32 | 32 | 2 | 0 | 0 / 32 / 25 | 23 | 1.53e-12 |
| [edgeP3t1w32a324-t-qr](../results/subsets/columns/edgeP3t1w32a324-lu.csv.gz) | 324..355 | 32 | 32 | 2 | 2 | 0 / 32 / 23 | 21 | 1.51e-12 |
| [edgeP3t1w32a326-t-auto](../results/subsets/columns/edgeP3t1w32a326-lu.csv.gz) | 326..357 | 32 | 32 | 2 | 0 | 0 / 32 / 28 | 25 | 1.54e-12 |
| [edgeP3t1w32a326-t-qr](../results/subsets/columns/edgeP3t1w32a326-lu.csv.gz) | 326..357 | 32 | 32 | 2 | 2 | 0 / 32 / 28 | 25 | 1.51e-12 |

## field

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [check4f1350256-w-off](../results/subsets/columns/check4f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check4f1350256-w-auto](../results/subsets/columns/check4f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check4f1350256-w-qr](../results/subsets/columns/check4f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check4f1350256-t-off](../results/subsets/columns/check4f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.83e-13 |
| [check4f1350256-t-qr](../results/subsets/columns/check4f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.83e-13 |
| [check4f1350117-w-off](../results/subsets/columns/check4f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 0 | 0 | 0 / 0 / 92 | 92 | 4.56e-13 |
| [check4f1350117-w-auto](../results/subsets/columns/check4f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 0 | 0 / 0 / 92 | 92 | 4.61e-13 |
| [check4f1350117-w-qr](../results/subsets/columns/check4f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 2 | 0 / 0 / 92 | 92 | 4.56e-13 |
| [check4f1350117-t-off](../results/subsets/columns/check4f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 0 | 0 | 0 / 0 / 0 | 0 | 6.85e-13 |
| [check4f1350117-t-qr](../results/subsets/columns/check4f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 2 | 0 / 0 / 0 | 0 | 6.85e-13 |
| [check1f1350256-w-off](../results/subsets/columns/check1f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check1f1350256-w-auto](../results/subsets/columns/check1f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check1f1350256-w-qr](../results/subsets/columns/check1f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.56e-13 |
| [check1f1350256-t-off](../results/subsets/columns/check1f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.83e-13 |
| [check1f1350256-t-qr](../results/subsets/columns/check1f1350256-lu.csv.gz) | 255 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.83e-13 |
| [check1f1350117-w-off](../results/subsets/columns/check1f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 0 | 0 | 0 / 0 / 92 | 92 | 4.56e-13 |
| [check1f1350117-w-auto](../results/subsets/columns/check1f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 0 | 0 / 0 / 92 | 92 | 4.61e-13 |
| [check1f1350117-w-qr](../results/subsets/columns/check1f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 2 | 0 / 0 / 92 | 92 | 4.56e-13 |
| [check1f1350117-t-off](../results/subsets/columns/check1f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 0 | 0 | 0 / 0 / 0 | 0 | 6.85e-13 |
| [check1f1350117-t-qr](../results/subsets/columns/check1f1350117-lu.csv.gz) | 139..255 | 117 | 117 | 2 | 2 | 0 / 0 / 0 | 0 | 6.85e-13 |

## first

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [smallQR4-t-auto](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 0 | 0 / 20 / 0 | 0 | 1.58e-12 |
| [smallQR4-t-qr](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 4 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [smallQR4-w-auto](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 0 | 0 / 26 / 0 | 0 | 1.79e-12 |
| [smallQR4-w-qr](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 4 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [smallQR4-w-off](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [smallQR4-t-off](../results/subsets/columns/smallQR4-lu.csv.gz) | 0..31 | 32 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [smallQR1-t-auto](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 0 | 0 / 20 / 0 | 0 | 1.58e-12 |
| [smallQR1-t-qr](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 4 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [smallQR1-w-auto](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 0 | 0 / 26 / 0 | 0 | 1.79e-12 |
| [smallQR1-w-qr](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 4 | 4 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [smallQR1-w-off](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [smallQR1-t-off](../results/subsets/columns/smallQR1-lu.csv.gz) | 0..31 | 32 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [short31-t-auto](../results/subsets/columns/short31-lu.csv.gz) | 0..30 | 31 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [short31-t-qr](../results/subsets/columns/short31-lu.csv.gz) | 0..30 | 31 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [short31-w-auto](../results/subsets/columns/short31-lu.csv.gz) | 0..30 | 31 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [short31-w-qr](../results/subsets/columns/short31-lu.csv.gz) | 0..30 | 31 | 28 | 0 | 0 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [short32-t-auto](../results/subsets/columns/short32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 0 | 0 / 0 / 0 | 0 | 7.47e-13 |
| [short32-t-qr](../results/subsets/columns/short32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 2.59e-13 |
| [short32-w-auto](../results/subsets/columns/short32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 0 | 0 / 0 / 0 | 0 | 9.54e-13 |
| [short32-w-qr](../results/subsets/columns/short32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [short44-t-auto](../results/subsets/columns/short44-lu.csv.gz) | 0..43 | 44 | 44 | 2 | 0 | 0 / 40 / 0 | 0 | 1.68e-12 |
| [short44-t-qr](../results/subsets/columns/short44-lu.csv.gz) | 0..43 | 44 | 44 | 2 | 2 | 0 / 0 / 0 | 0 | 2.6e-13 |
| [short44-w-auto](../results/subsets/columns/short44-lu.csv.gz) | 0..43 | 44 | 44 | 2 | 0 | 0 / 43 / 0 | 0 | 1.89e-12 |
| [short44-w-qr](../results/subsets/columns/short44-lu.csv.gz) | 0..43 | 44 | 44 | 2 | 2 | 0 / 0 / 0 | 0 | 4.65e-13 |
| [single74-s-auto](../results/subsets/columns/single74-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 4.17e-12 |
| [single74-s-qr](../results/subsets/columns/single74-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 4.17e-12 |
| [single74-t-qr](../results/subsets/columns/single74-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 2.56e-13 |
| [single74-w-qr](../results/subsets/columns/single74-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 4.54e-13 |
| [high1-s-auto](../results/subsets/columns/high1-lu.csv.gz) | 277 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 2.88e-12 |
| [high1-s-qr](../results/subsets/columns/high1-lu.csv.gz) | 277 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 2.88e-12 |
| [high1-w-qr](../results/subsets/columns/high1-lu.csv.gz) | 277 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 3.5e-13 |
| [high1-t-qr](../results/subsets/columns/high1-lu.csv.gz) | 277 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 2.21e-13 |
| [high105-s-off](../results/subsets/columns/high105-lu.csv.gz) | 256..360 | 105 | 105 | 0 | 0 | 0 / 105 / 70 | 70 | 2.89e-12 |
| [high105-s-auto](../results/subsets/columns/high105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 0 | 0 / 105 / 60 | 60 | 2.89e-12 |
| [high105-s-qr](../results/subsets/columns/high105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 2 | 0 / 105 / 70 | 70 | 2.89e-12 |
| [high105-w-qr](../results/subsets/columns/high105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 2 | 0 / 0 / 0 | 0 | 3.57e-13 |

## footprint

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [one6t1-s-qr](../results/subsets/columns/one6t1-lu.csv.gz) | 0 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 1.42e-13 |
| [one6t1-w-qr](../results/subsets/columns/one6t1-lu.csv.gz) | 0 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 1.84e-14 |
| [one6t4-s-qr](../results/subsets/columns/one6t4-lu.csv.gz) | 0 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 1.42e-13 |
| [one6t4-w-qr](../results/subsets/columns/one6t4-lu.csv.gz) | 0 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 1.84e-14 |

## highorder

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [onecoatSkewP3d205-w-off](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 1 / 0 / 0 | 0 | 8.55e-13 |
| [onecoatSkewP3d205-t-off](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 5.93e-13 |
| [onecoatSkewP3d205-w-qr](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 1 / 0 / 0 | 0 | 8.55e-13 |
| [onecoatSkewP3d205-t-qr](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 5.93e-13 |
| [onecoatSkewP3d205-s-off](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 3.89e-12 |
| [onecoatSkewP3d205-s-qr](../results/subsets/columns/onecoatSkewP3d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 3.89e-12 |
| [onecoatSkewP3t1d205-w-off](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 1 / 0 / 0 | 0 | 8.55e-13 |
| [onecoatSkewP3t1d205-t-off](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 5.93e-13 |
| [onecoatSkewP3t1d205-w-qr](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 1 / 0 / 0 | 0 | 8.55e-13 |
| [onecoatSkewP3t1d205-t-qr](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 5.93e-13 |
| [onecoatSkewP3t1d205-s-off](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 3.89e-12 |
| [onecoatSkewP3t1d205-s-qr](../results/subsets/columns/onecoatSkewP3t1d205-lu.csv.gz) | 205 | 1 | 256 | 0 | 0 | 0 / 2 / 0 | 0 | 3.89e-12 |
| [onecoatHighP2d194-w-off](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 7.58e-13 |
| [onecoatHighP2d194-t-off](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.89e-13 |
| [onecoatHighP2d194-w-qr](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 7.58e-13 |
| [onecoatHighP2d194-t-qr](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 6.89e-13 |
| [onecoatHighP2d194-s-off](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 2 | 8.02e-12 |
| [onecoatHighP2d194-s-qr](../results/subsets/columns/onecoatHighP2d194-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 2 | 8.02e-12 |
| [onecoatHighP3d271-w-off](../results/subsets/columns/onecoatHighP3d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 2.01e-12 |
| [onecoatHighP3d271-t-off](../results/subsets/columns/onecoatHighP3d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.79e-12 |
| [onecoatHighP3d271-w-qr](../results/subsets/columns/onecoatHighP3d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 2.01e-12 |
| [onecoatHighP3d271-t-qr](../results/subsets/columns/onecoatHighP3d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.79e-12 |
| [onecoatHighP3t1d271-w-off](../results/subsets/columns/onecoatHighP3t1d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 2.01e-12 |
| [onecoatHighP3t1d271-t-off](../results/subsets/columns/onecoatHighP3t1d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.79e-12 |
| [onecoatHighP3t1d271-w-qr](../results/subsets/columns/onecoatHighP3t1d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 2.01e-12 |
| [onecoatHighP3t1d271-t-qr](../results/subsets/columns/onecoatHighP3t1d271-lu.csv.gz) | 271 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.79e-12 |
| [onecoatHighP3d11-w-off](../results/subsets/columns/onecoatHighP3d11-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.78e-12 |
| [onecoatHighP3d11-t-off](../results/subsets/columns/onecoatHighP3d11-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.54e-12 |
| [onecoatHighP3d11-w-qr](../results/subsets/columns/onecoatHighP3d11-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.78e-12 |
| [onecoatHighP3d11-t-qr](../results/subsets/columns/onecoatHighP3d11-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.54e-12 |
| [onecoatHighP3d214-w-off](../results/subsets/columns/onecoatHighP3d214-lu.csv.gz) | 214 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.78e-12 |
| [onecoatHighP3d214-t-off](../results/subsets/columns/onecoatHighP3d214-lu.csv.gz) | 214 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.63e-12 |
| [onecoatHighP3d214-w-qr](../results/subsets/columns/onecoatHighP3d214-lu.csv.gz) | 214 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.78e-12 |
| [onecoatHighP3d214-t-qr](../results/subsets/columns/onecoatHighP3d214-lu.csv.gz) | 214 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.63e-12 |

## material

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [coatOffsetOne-s-off](../results/subsets/columns/coatOffsetOne-lu.csv.gz) | 346 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.57e-12 |
| [coatOffsetOne-s-qr](../results/subsets/columns/coatOffsetOne-lu.csv.gz) | 346 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.57e-12 |
| [coatOffsetOne-w-qr](../results/subsets/columns/coatOffsetOne-lu.csv.gz) | 346 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 2.88e-13 |
| [coatOffsetOne-t-qr](../results/subsets/columns/coatOffsetOne-lu.csv.gz) | 346 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 1.27e-13 |
| [coatSkewHighOne-s-off](../results/subsets/columns/coatSkewHighOne-lu.csv.gz) | 149 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 2 | 5.43e-12 |
| [coatSkewHighOne-s-qr](../results/subsets/columns/coatSkewHighOne-lu.csv.gz) | 149 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 2 | 5.43e-12 |
| [coatSkewHighOne-w-qr](../results/subsets/columns/coatSkewHighOne-lu.csv.gz) | 149 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 3.79e-13 |
| [coatSkewHighOne-t-qr](../results/subsets/columns/coatSkewHighOne-lu.csv.gz) | 149 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 4.57e-13 |
| [coatMixedOne-s-off](../results/subsets/columns/coatMixedOne-lu.csv.gz) | 159 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 1 | 5.52e-12 |
| [coatMixedOne-s-qr](../results/subsets/columns/coatMixedOne-lu.csv.gz) | 159 | 1 | 256 | 0 | 0 | 0 / 2 / 2 | 1 | 5.52e-12 |
| [coatMixedOne-w-qr](../results/subsets/columns/coatMixedOne-lu.csv.gz) | 159 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 3.49e-13 |
| [coatMixedOne-t-qr](../results/subsets/columns/coatMixedOne-lu.csv.gz) | 159 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 4.97e-13 |
| [coatSkewHighUntil256-s-auto](../results/subsets/columns/coatSkewHighUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 0 | 0 / 512 / 409 | 352 | 7.37e-12 |
| [coatSkewHighUntil256-s-qr](../results/subsets/columns/coatSkewHighUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 2 | 0 / 512 / 410 | 353 | 7.37e-12 |
| [coatSkewHighUntil256-s-off](../results/subsets/columns/coatSkewHighUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 0 | 0 | 0 / 512 / 410 | 353 | 7.37e-12 |
| [coatMixedUntil256-s-auto](../results/subsets/columns/coatMixedUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 0 | 0 / 512 / 277 | 251 | 6.5e-12 |
| [coatMixedUntil256-s-qr](../results/subsets/columns/coatMixedUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 2 | 2 | 0 / 512 / 276 | 250 | 6.51e-12 |
| [coatMixedUntil256-s-off](../results/subsets/columns/coatMixedUntil256-lu.csv.gz) | 0..255 | 256 | 256 | 0 | 0 | 0 / 512 / 276 | 250 | 6.51e-12 |
| [coatHighUntil278-s-auto](../results/subsets/columns/coatHighUntil278-lu.csv.gz) | 0..277 | 278 | 256 | 1 | 0 | 0 / 278 / 200 | 200 | 2.94e-12 |
| [coatHighUntil278-s-qr](../results/subsets/columns/coatHighUntil278-lu.csv.gz) | 0..277 | 278 | 256 | 1 | 1 | 0 / 278 / 200 | 200 | 2.94e-12 |
| [coatHighUntil278-s-off](../results/subsets/columns/coatHighUntil278-lu.csv.gz) | 0..277 | 278 | 256 | 0 | 0 | 0 / 278 / 200 | 200 | 2.94e-12 |
| [coatHighUntil303-s-auto](../results/subsets/columns/coatHighUntil303-lu.csv.gz) | 0..302 | 303 | 256 | 2 | 0 | 0 / 303 / 221 | 221 | 2.94e-12 |
| [coatHighUntil303-s-qr](../results/subsets/columns/coatHighUntil303-lu.csv.gz) | 0..302 | 303 | 256 | 2 | 2 | 0 / 303 / 247 | 247 | 2.94e-12 |
| [coatHighUntil303-s-off](../results/subsets/columns/coatHighUntil303-lu.csv.gz) | 0..302 | 303 | 256 | 0 | 0 | 0 / 303 / 247 | 247 | 2.94e-12 |
| [coatOffsetEnd32-t-auto](../results/subsets/columns/coatOffsetEnd32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 0 | 0 / 0 / 0 | 0 | 4.85e-13 |
| [coatOffsetEnd32-t-qr](../results/subsets/columns/coatOffsetEnd32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 1.29e-13 |
| [coatOffsetEnd32-w-auto](../results/subsets/columns/coatOffsetEnd32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 0 | 0 / 0 / 0 | 0 | 6.42e-13 |
| [coatOffsetEnd32-w-qr](../results/subsets/columns/coatOffsetEnd32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 2.88e-13 |
| [coatOffsetEnd105-t-auto](../results/subsets/columns/coatOffsetEnd105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 0 | 0 / 0 / 0 | 0 | 3.47e-13 |
| [coatOffsetEnd105-t-qr](../results/subsets/columns/coatOffsetEnd105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 2 | 0 / 0 / 0 | 0 | 1.4e-13 |
| [coatOffsetEnd105-w-auto](../results/subsets/columns/coatOffsetEnd105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 0 | 0 / 0 / 0 | 0 | 4.83e-13 |
| [coatOffsetEnd105-w-qr](../results/subsets/columns/coatOffsetEnd105-lu.csv.gz) | 256..360 | 105 | 105 | 2 | 2 | 0 / 0 / 0 | 0 | 2.88e-13 |

## prospective

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [prospectiveP2t4w29a172-s-auto](../results/subsets/columns/prospectiveP2t4w29a172-lu.csv.gz) | 172..203 | 32 | 29 | 4 | 0 | 0 / 64 / 47 | 47 | 8.82e-12 |
| [prospectiveP2t4w29a172-s-qr](../results/subsets/columns/prospectiveP2t4w29a172-lu.csv.gz) | 172..203 | 32 | 29 | 4 | 4 | 0 / 64 / 48 | 48 | 8.82e-12 |
| [prospectiveP2t4w31a173-s-auto](../results/subsets/columns/prospectiveP2t4w31a173-lu.csv.gz) | 173..204 | 32 | 31 | 2 | 0 | 0 / 64 / 48 | 48 | 8.77e-12 |
| [prospectiveP2t4w31a173-s-qr](../results/subsets/columns/prospectiveP2t4w31a173-lu.csv.gz) | 173..204 | 32 | 31 | 2 | 2 | 0 / 64 / 48 | 48 | 8.78e-12 |
| [prospectiveP2t4w31a193-s-auto](../results/subsets/columns/prospectiveP2t4w31a193-lu.csv.gz) | 193..224 | 32 | 31 | 2 | 0 | 0 / 64 / 60 | 57 | 8.03e-12 |
| [prospectiveP2t4w31a193-s-qr](../results/subsets/columns/prospectiveP2t4w31a193-lu.csv.gz) | 193..224 | 32 | 31 | 2 | 2 | 0 / 64 / 60 | 60 | 8.05e-12 |
| [prospectiveP2t4w27a181-s-auto](../results/subsets/columns/prospectiveP2t4w27a181-lu.csv.gz) | 181..212 | 32 | 27 | 4 | 0 | 0 / 64 / 49 | 49 | 8.49e-12 |
| [prospectiveP2t4w27a181-s-qr](../results/subsets/columns/prospectiveP2t4w27a181-lu.csv.gz) | 181..212 | 32 | 27 | 4 | 4 | 0 / 64 / 51 | 51 | 8.49e-12 |
| [prospectiveP3t4w27a190-t-auto](../results/subsets/columns/prospectiveP3t4w27a190-lu.csv.gz) | 190..221 | 32 | 27 | 4 | 0 | 0 / 32 / 45 | 44 | 1.73e-12 |
| [prospectiveP3t4w27a190-t-qr](../results/subsets/columns/prospectiveP3t4w27a190-lu.csv.gz) | 190..221 | 32 | 27 | 4 | 4 | 0 / 32 / 49 | 47 | 1.68e-12 |
| [prospectiveP3t1w27a190-t-auto](../results/subsets/columns/prospectiveP3t1w27a190-lu.csv.gz) | 190..221 | 32 | 27 | 4 | 0 | 0 / 32 / 45 | 44 | 1.73e-12 |
| [prospectiveP3t1w27a190-t-qr](../results/subsets/columns/prospectiveP3t1w27a190-lu.csv.gz) | 190..221 | 32 | 27 | 4 | 4 | 0 / 32 / 49 | 47 | 1.68e-12 |
| [prospectiveP3t4w29a326-t-auto](../results/subsets/columns/prospectiveP3t4w29a326-lu.csv.gz) | 326..357 | 32 | 29 | 4 | 0 | 0 / 32 / 27 | 24 | 1.55e-12 |
| [prospectiveP3t4w29a326-t-qr](../results/subsets/columns/prospectiveP3t4w29a326-lu.csv.gz) | 326..357 | 32 | 29 | 4 | 4 | 0 / 32 / 28 | 25 | 1.51e-12 |
| [prospectiveP3t1w29a326-t-auto](../results/subsets/columns/prospectiveP3t1w29a326-lu.csv.gz) | 326..357 | 32 | 29 | 4 | 0 | 0 / 32 / 27 | 24 | 1.55e-12 |
| [prospectiveP3t1w29a326-t-qr](../results/subsets/columns/prospectiveP3t1w29a326-lu.csv.gz) | 326..357 | 32 | 29 | 4 | 4 | 0 / 32 / 28 | 25 | 1.51e-12 |
| [prospectiveP3t4w31a185-t-auto](../results/subsets/columns/prospectiveP3t4w31a185-lu.csv.gz) | 185..216 | 32 | 31 | 2 | 0 | 0 / 32 / 60 | 56 | 1.65e-12 |
| [prospectiveP3t4w31a185-t-qr](../results/subsets/columns/prospectiveP3t4w31a185-lu.csv.gz) | 185..216 | 32 | 31 | 2 | 2 | 0 / 32 / 61 | 57 | 1.65e-12 |
| [prospectiveP3t1w27a320-t-auto](../results/subsets/columns/prospectiveP3t1w27a320-lu.csv.gz) | 320..351 | 32 | 27 | 4 | 0 | 0 / 32 / 14 | 12 | 1.57e-12 |
| [prospectiveP3t1w27a320-t-qr](../results/subsets/columns/prospectiveP3t1w27a320-lu.csv.gz) | 320..351 | 32 | 27 | 4 | 4 | 0 / 32 / 15 | 13 | 1.53e-12 |

## repeat

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [repcoatHigh1n246x32-s-auto](../results/subsets/columns/repcoatHigh1n246x32-lu.csv.gz) | 246..277 | 32 | 32 | 2 | 0 | 0 / 32 / 32 | 32 | 2.89e-12 |
| [repcoatHigh1n246x32-s-qr](../results/subsets/columns/repcoatHigh1n246x32-lu.csv.gz) | 246..277 | 32 | 32 | 2 | 2 | 0 / 32 / 33 | 33 | 2.89e-12 |
| [repcoatSkewP3t1n190x32-w-qr](../results/subsets/columns/repcoatSkewP3t1n190x32-lu.csv.gz) | 190..221 | 32 | 32 | 2 | 2 | 32 / 0 / 0 | 0 | 8.95e-13 |
| [repcoatSkewP3t1n190x32-t-qr](../results/subsets/columns/repcoatSkewP3t1n190x32-lu.csv.gz) | 190..221 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 6.14e-13 |
| [repfield1350t1n240x32-w-qr](../results/subsets/columns/repfield1350t1n240x32-lu.csv.gz) | 240..271 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 4.56e-13 |
| [repfield1350t1n240x32-t-qr](../results/subsets/columns/repfield1350t1n240x32-lu.csv.gz) | 240..271 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 6.85e-13 |
| [repfield1340t4n298x1-w-off](../results/subsets/columns/repfield1340t4n298x1-lu.csv.gz) | 298 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.62e-13 |
| [repfield1340t4n298x1-w-qr](../results/subsets/columns/repfield1340t4n298x1-lu.csv.gz) | 298 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 4.62e-13 |
| [repfield1340t4n298x1-t-qr](../results/subsets/columns/repfield1340t4n298x1-lu.csv.gz) | 298 | 1 | 256 | 0 | 0 | 0 / 0 / 0 | 0 | 7.15e-13 |
| [repfield1340t4n282x32-w-off](../results/subsets/columns/repfield1340t4n282x32-lu.csv.gz) | 282..313 | 32 | 32 | 0 | 0 | 0 / 0 / 32 | 32 | 4.85e-13 |
| [repfield1340t4n282x32-w-qr](../results/subsets/columns/repfield1340t4n282x32-lu.csv.gz) | 282..313 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 4.85e-13 |
| [repfield1340t4n282x32-t-qr](../results/subsets/columns/repfield1340t4n282x32-lu.csv.gz) | 282..313 | 32 | 32 | 2 | 2 | 0 / 0 / 0 | 0 | 7.47e-13 |
| [repcoatHighP3t1n11x1-w-qr](../results/subsets/columns/repcoatHighP3t1n11x1-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.78e-12 |
| [repcoatHighP3t1n11x1-t-qr](../results/subsets/columns/repcoatHighP3t1n11x1-lu.csv.gz) | 11 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.54e-12 |
| [repcoatHighP3t1n181x1-w-qr](../results/subsets/columns/repcoatHighP3t1n181x1-lu.csv.gz) | 181 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.75e-12 |
| [repcoatHighP3t1n181x1-t-qr](../results/subsets/columns/repcoatHighP3t1n181x1-lu.csv.gz) | 181 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.51e-12 |
| [repcoatHighP3t1n0x32-w-qr](../results/subsets/columns/repcoatHighP3t1n0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.81e-12 |
| [repcoatHighP3t1n0x32-t-qr](../results/subsets/columns/repcoatHighP3t1n0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 58 | 54 | 1.6e-12 |
| [repcoatHighP3t1n168x32-w-qr](../results/subsets/columns/repcoatHighP3t1n168x32-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 32 | 32 | 1.78e-12 |
| [repcoatHighP3t1n168x32-t-qr](../results/subsets/columns/repcoatHighP3t1n168x32-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 64 | 64 | 1.57e-12 |
| [repcoatHighP3t1n256x32-w-qr](../results/subsets/columns/repcoatHighP3t1n256x32-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 2 | 0 / 32 / 32 | 32 | 2.01e-12 |
| [repcoatHighP3t1n256x32-t-qr](../results/subsets/columns/repcoatHighP3t1n256x32-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 2 | 0 / 32 / 60 | 54 | 1.8e-12 |
| [repcoatHighP3t1n198x32-t-auto](../results/subsets/columns/repcoatHighP3t1n198x32-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 0 | 0 / 32 / 31 | 28 | 1.73e-12 |
| [repcoatHighP3t1n198x32-t-qr](../results/subsets/columns/repcoatHighP3t1n198x32-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 2 | 0 / 32 / 33 | 31 | 1.72e-12 |
| [repcoatHighP3t1n329x32-t-auto](../results/subsets/columns/repcoatHighP3t1n329x32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 0 | 0 / 32 / 36 | 31 | 1.55e-12 |
| [repcoatHighP3t1n329x32-t-qr](../results/subsets/columns/repcoatHighP3t1n329x32-lu.csv.gz) | 329..360 | 32 | 32 | 2 | 2 | 0 / 32 / 36 | 31 | 1.51e-12 |
| [repcoatHighP3n315x32-t-auto](../results/subsets/columns/repcoatHighP3n315x32-lu.csv.gz) | 315..346 | 32 | 32 | 2 | 0 | 0 / 32 / 6 | 5 | 1.57e-12 |
| [repcoatHighP3n315x32-t-qr](../results/subsets/columns/repcoatHighP3n315x32-lu.csv.gz) | 315..346 | 32 | 32 | 2 | 2 | 0 / 32 / 5 | 3 | 1.55e-12 |
| [repcoatHighP3n320x32-t-auto](../results/subsets/columns/repcoatHighP3n320x32-lu.csv.gz) | 320..351 | 32 | 32 | 2 | 0 | 0 / 32 / 14 | 12 | 1.56e-12 |
| [repcoatHighP3n320x32-t-qr](../results/subsets/columns/repcoatHighP3n320x32-lu.csv.gz) | 320..351 | 32 | 32 | 2 | 2 | 0 / 32 / 15 | 13 | 1.53e-12 |
| [repcoatHighP3n183x32-t-auto](../results/subsets/columns/repcoatHighP3n183x32-lu.csv.gz) | 183..214 | 32 | 32 | 2 | 0 | 0 / 32 / 61 | 58 | 1.65e-12 |
| [repcoatHighP3n183x32-t-qr](../results/subsets/columns/repcoatHighP3n183x32-lu.csv.gz) | 183..214 | 32 | 32 | 2 | 2 | 0 / 32 / 64 | 61 | 1.63e-12 |

## smaller

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [tinydense640a130x1-w-qr](../results/subsets/columns/tinydense640a130x1-lu.csv.gz) | 130 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1e-12 |
| [tinydense640a99x32-w-qr](../results/subsets/columns/tinydense640a99x32-lu.csv.gz) | 99..130 | 32 | 32 | 2 | 2 | 0 / 11 / 0 | 0 | 1e-12 |
| [tinydense800a217x1-w-qr](../results/subsets/columns/tinydense800a217x1-lu.csv.gz) | 217 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.71e-12 |
| [tinydense800a186x32-w-qr](../results/subsets/columns/tinydense800a186x32-lu.csv.gz) | 186..217 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.71e-12 |
| [tinydense960a212x1-w-qr](../results/subsets/columns/tinydense960a212x1-lu.csv.gz) | 212 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.75e-12 |
| [tinydense960a181x32-w-qr](../results/subsets/columns/tinydense960a181x32-lu.csv.gz) | 181..212 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.75e-12 |
| [tinylargeP2a27x1-w-qr](../results/subsets/columns/tinylargeP2a27x1-lu.csv.gz) | 27 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.5e-12 |
| [tinylargeP2a0x32-w-qr](../results/subsets/columns/tinylargeP2a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.5e-12 |
| [tinylargeP3a198x1-t-qr](../results/subsets/columns/tinylargeP3a198x1-lu.csv.gz) | 198 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.47e-12 |
| [tinylargeP3a198x1-w-qr](../results/subsets/columns/tinylargeP3a198x1-lu.csv.gz) | 198 | 1 | 256 | 0 | 0 | 0 / 2 / 1 | 1 | 3.68e-12 |
| [tinylargeP3a197x32-t-qr](../results/subsets/columns/tinylargeP3a197x32-lu.csv.gz) | 197..228 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.5e-12 |
| [tinylargeP3a197x32-w-qr](../results/subsets/columns/tinylargeP3a197x32-lu.csv.gz) | 197..228 | 32 | 32 | 2 | 2 | 0 / 64 / 8 | 8 | 3.7e-12 |
| [tinynear620t4a124x1-w-qr](../results/subsets/columns/tinynear620t4a124x1-lu.csv.gz) | 124 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.03e-12 |
| [tinynear620t4a93x32-w-qr](../results/subsets/columns/tinynear620t4a93x32-lu.csv.gz) | 93..124 | 32 | 32 | 2 | 2 | 0 / 26 / 0 | 0 | 1.03e-12 |
| [tinynear640t1a130x1-w-qr](../results/subsets/columns/tinynear640t1a130x1-lu.csv.gz) | 130 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1e-12 |
| [tinynear640t1a99x32-w-qr](../results/subsets/columns/tinynear640t1a99x32-lu.csv.gz) | 99..130 | 32 | 32 | 2 | 2 | 0 / 11 / 0 | 0 | 1e-12 |
| [tinynear660t4a131x1-w-qr](../results/subsets/columns/tinynear660t4a131x1-lu.csv.gz) | 131 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.03e-12 |
| [tinynear660t4a100x32-w-qr](../results/subsets/columns/tinynear660t4a100x32-lu.csv.gz) | 100..131 | 32 | 32 | 2 | 2 | 0 / 31 / 0 | 0 | 1.03e-12 |
| [tinyp3c190a122x1-w-qr](../results/subsets/columns/tinyp3c190a122x1-lu.csv.gz) | 122 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.42e-12 |
| [tinyp3c190a91x32-w-qr](../results/subsets/columns/tinyp3c190a91x32-lu.csv.gz) | 91..122 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.42e-12 |
| [tinyp3c250a227x1-w-qr](../results/subsets/columns/tinyp3c250a227x1-lu.csv.gz) | 227 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 2.04e-12 |
| [tinyp3c250a196x32-w-qr](../results/subsets/columns/tinyp3c250a196x32-lu.csv.gz) | 196..227 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 2.04e-12 |

## smallerBoundary

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [tinylimit44t1a74x1-t-qr](../results/subsets/columns/tinylimit44t1a74x1-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.5e-13 |
| [tinylimit44t1a274x1-w-qr](../results/subsets/columns/tinylimit44t1a274x1-lu.csv.gz) | 274 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.56e-13 |
| [tinylimit44t1a43x32-t-qr](../results/subsets/columns/tinylimit44t1a43x32-lu.csv.gz) | 43..74 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 7.5e-13 |
| [tinylimit44t1a243x32-w-qr](../results/subsets/columns/tinylimit44t1a243x32-lu.csv.gz) | 243..274 | 32 | 32 | 2 | 2 | 0 / 0 / 31 | 18 | 7.56e-13 |
| [tinylimit44t4a74x1-t-qr](../results/subsets/columns/tinylimit44t4a74x1-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.5e-13 |
| [tinylimit44t4a274x1-w-qr](../results/subsets/columns/tinylimit44t4a274x1-lu.csv.gz) | 274 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.56e-13 |
| [tinylimit44t4a43x32-t-qr](../results/subsets/columns/tinylimit44t4a43x32-lu.csv.gz) | 43..74 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 7.5e-13 |
| [tinylimit44t4a243x32-w-qr](../results/subsets/columns/tinylimit44t4a243x32-lu.csv.gz) | 243..274 | 32 | 32 | 2 | 2 | 0 / 0 / 31 | 18 | 7.56e-13 |
| [tinylimit50t1a111x1-w-qr](../results/subsets/columns/tinylimit50t1a111x1-lu.csv.gz) | 111 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 8.41e-13 |
| [tinylimit50t1a108x32-w-auto](../results/subsets/columns/tinylimit50t1a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 0 | 0 / 0 / 32 | 31 | 8.47e-13 |
| [tinylimit50t1a108x32-w-qr](../results/subsets/columns/tinylimit50t1a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 8.49e-13 |
| [tinylimit50t4a112x1-w-qr](../results/subsets/columns/tinylimit50t4a112x1-lu.csv.gz) | 112 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 8.38e-13 |
| [tinylimit50t4a108x32-w-auto](../results/subsets/columns/tinylimit50t4a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 0 | 0 / 0 / 32 | 31 | 8.47e-13 |
| [tinylimit50t4a108x32-w-qr](../results/subsets/columns/tinylimit50t4a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 8.49e-13 |
| [tinylimit51t1a7x1-t-qr](../results/subsets/columns/tinylimit51t1a7x1-lu.csv.gz) | 7 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 8.74e-13 |
| [tinylimit51t1a0x32-t-auto](../results/subsets/columns/tinylimit51t1a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 0 | 0 / 0 / 14 | 14 | 8.86e-13 |
| [tinylimit51t1a0x32-t-qr](../results/subsets/columns/tinylimit51t1a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 0 / 12 | 12 | 8.83e-13 |
| [tinylimit51t4a7x1-t-qr](../results/subsets/columns/tinylimit51t4a7x1-lu.csv.gz) | 7 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 8.74e-13 |
| [tinylimit51t4a0x32-t-auto](../results/subsets/columns/tinylimit51t4a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 0 | 0 / 0 / 14 | 14 | 8.86e-13 |
| [tinylimit51t4a0x32-t-qr](../results/subsets/columns/tinylimit51t4a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 0 / 12 | 12 | 8.83e-13 |
| [tinylimit54t1a269x1-t-qr](../results/subsets/columns/tinylimit54t1a269x1-lu.csv.gz) | 269 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.06e-12 |
| [tinylimit54t1a237x32-t-auto](../results/subsets/columns/tinylimit54t1a237x32-lu.csv.gz) | 237..268 | 32 | 32 | 2 | 0 | 0 / 32 / 0 | 0 | 1.08e-12 |
| [tinylimit54t1a237x32-t-qr](../results/subsets/columns/tinylimit54t1a237x32-lu.csv.gz) | 237..268 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.06e-12 |
| [tinylimit54t4a269x1-t-qr](../results/subsets/columns/tinylimit54t4a269x1-lu.csv.gz) | 269 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.06e-12 |
| [tinylimit54t4a237x32-t-auto](../results/subsets/columns/tinylimit54t4a237x32-lu.csv.gz) | 237..268 | 32 | 32 | 2 | 0 | 0 / 32 / 0 | 0 | 1.08e-12 |
| [tinylimit54t4a237x32-t-qr](../results/subsets/columns/tinylimit54t4a237x32-lu.csv.gz) | 237..268 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.06e-12 |
| [tinylimit55t1a303x1-t-qr](../results/subsets/columns/tinylimit55t1a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.01e-12 |
| [tinylimit55t1a303x1-w-qr](../results/subsets/columns/tinylimit55t1a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.02e-12 |
| [tinylimit55t1a58x1-w-qr](../results/subsets/columns/tinylimit55t1a58x1-lu.csv.gz) | 58 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 9.87e-13 |
| [tinylimit55t1a52x32-w-auto](../results/subsets/columns/tinylimit55t1a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 0 | 0 / 12 / 54 | 50 | 1.02e-12 |
| [tinylimit55t1a52x32-w-qr](../results/subsets/columns/tinylimit55t1a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 2 | 0 / 16 / 54 | 50 | 1e-12 |
| [tinylimit55t1a284x32-s-auto](../results/subsets/columns/tinylimit55t1a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 0 | 0 / 64 / 46 | 45 | 8.29e-12 |
| [tinylimit55t1a284x32-s-qr](../results/subsets/columns/tinylimit55t1a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 2 | 0 / 64 / 44 | 44 | 8.28e-12 |
| [tinylimit55t1a284x32-t-qr](../results/subsets/columns/tinylimit55t1a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.02e-12 |
| [tinylimit55t4a303x1-t-qr](../results/subsets/columns/tinylimit55t4a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.01e-12 |
| [tinylimit55t4a303x1-w-qr](../results/subsets/columns/tinylimit55t4a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.02e-12 |
| [tinylimit55t4a58x1-w-qr](../results/subsets/columns/tinylimit55t4a58x1-lu.csv.gz) | 58 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 9.87e-13 |
| [tinylimit55t4a52x32-w-auto](../results/subsets/columns/tinylimit55t4a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 0 | 0 / 12 / 54 | 50 | 1.02e-12 |
| [tinylimit55t4a52x32-w-qr](../results/subsets/columns/tinylimit55t4a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 2 | 0 / 16 / 54 | 50 | 1e-12 |
| [tinylimit55t4a284x32-s-auto](../results/subsets/columns/tinylimit55t4a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 0 | 0 / 64 / 46 | 45 | 8.29e-12 |
| [tinylimit55t4a284x32-s-qr](../results/subsets/columns/tinylimit55t4a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 2 | 0 / 64 / 44 | 44 | 8.28e-12 |
| [tinylimit55t4a284x32-t-qr](../results/subsets/columns/tinylimit55t4a284x32-lu.csv.gz) | 284..315 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.02e-12 |
| [tinylimit56t1a244x1-w-qr](../results/subsets/columns/tinylimit56t1a244x1-lu.csv.gz) | 244 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.13e-13 |
| [tinylimit56t1a192x1-t-qr](../results/subsets/columns/tinylimit56t1a192x1-lu.csv.gz) | 192 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.41e-13 |
| [tinylimit56t1a200x32-t-auto](../results/subsets/columns/tinylimit56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 3 | 9.7e-13 |
| [tinylimit56t1a200x32-t-qr](../results/subsets/columns/tinylimit56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 13 | 6 | 9.5e-13 |
| [tinylimit56t1a200x32-w-auto](../results/subsets/columns/tinylimit56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 10 | 9.45e-13 |
| [tinylimit56t1a200x32-w-qr](../results/subsets/columns/tinylimit56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 15 | 11 | 9.4e-13 |
| [tinylimit56t4a244x1-w-qr](../results/subsets/columns/tinylimit56t4a244x1-lu.csv.gz) | 244 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.13e-13 |
| [tinylimit56t4a192x1-t-qr](../results/subsets/columns/tinylimit56t4a192x1-lu.csv.gz) | 192 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.41e-13 |
| [tinylimit56t4a200x32-t-auto](../results/subsets/columns/tinylimit56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 4 | 9.7e-13 |
| [tinylimit56t4a200x32-t-qr](../results/subsets/columns/tinylimit56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 13 | 6 | 9.5e-13 |
| [tinylimit56t4a200x32-w-auto](../results/subsets/columns/tinylimit56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 10 | 9.45e-13 |
| [tinylimit56t4a200x32-w-qr](../results/subsets/columns/tinylimit56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 15 | 11 | 9.4e-13 |

## smallerE

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [escanlimit54t1a231w31-t-auto](../results/subsets/columns/escanlimit54t1a231w31-lu.csv.gz) | 231..262 | 32 | 31 | 2 | 0 | 0 / 27 / 0 | 0 | 1.06e-12 |
| [escanlimit54t1a231w31-t-qr](../results/subsets/columns/escanlimit54t1a231w31-lu.csv.gz) | 231..262 | 32 | 31 | 2 | 2 | 0 / 26 / 0 | 0 | 1.06e-12 |
| [escanlimit54t4a231w31-t-auto](../results/subsets/columns/escanlimit54t4a231w31-lu.csv.gz) | 231..262 | 32 | 31 | 2 | 0 | 0 / 27 / 0 | 0 | 1.06e-12 |
| [escanlimit54t4a231w31-t-qr](../results/subsets/columns/escanlimit54t4a231w31-lu.csv.gz) | 231..262 | 32 | 31 | 2 | 2 | 0 / 26 / 0 | 0 | 1.06e-12 |

## smallerLadder

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [tinyagain56t1a244x1-w-qr](../results/subsets/columns/tinyagain56t1a244x1-lu.csv.gz) | 244 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.13e-13 |
| [tinyagain56t1a192x1-t-qr](../results/subsets/columns/tinyagain56t1a192x1-lu.csv.gz) | 192 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.41e-13 |
| [tinyagain56t1a200x32-t-auto](../results/subsets/columns/tinyagain56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 3 | 9.7e-13 |
| [tinyagain56t1a200x32-t-qr](../results/subsets/columns/tinyagain56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 13 | 6 | 9.5e-13 |
| [tinyagain56t1a200x32-w-auto](../results/subsets/columns/tinyagain56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 10 | 9.45e-13 |
| [tinyagain56t1a200x32-w-qr](../results/subsets/columns/tinyagain56t1a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 15 | 11 | 9.4e-13 |
| [tinyagain56t4a244x1-w-qr](../results/subsets/columns/tinyagain56t4a244x1-lu.csv.gz) | 244 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.13e-13 |
| [tinyagain56t4a192x1-t-qr](../results/subsets/columns/tinyagain56t4a192x1-lu.csv.gz) | 192 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.41e-13 |
| [tinyagain56t4a200x32-t-auto](../results/subsets/columns/tinyagain56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 4 | 9.7e-13 |
| [tinyagain56t4a200x32-t-qr](../results/subsets/columns/tinyagain56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 13 | 6 | 9.5e-13 |
| [tinyagain56t4a200x32-w-auto](../results/subsets/columns/tinyagain56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 0 | 0 / 0 / 10 | 10 | 9.45e-13 |
| [tinyagain56t4a200x32-w-qr](../results/subsets/columns/tinyagain56t4a200x32-lu.csv.gz) | 200..231 | 32 | 32 | 2 | 2 | 0 / 0 / 15 | 11 | 9.4e-13 |
| [tinycoatHighN104P3a256x1-t-qr](../results/subsets/columns/tinycoatHighN104P3a256x1-lu.csv.gz) | 256 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.75e-12 |
| [tinycoatHighN104P3a256x1-w-qr](../results/subsets/columns/tinycoatHighN104P3a256x1-lu.csv.gz) | 256 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 2.07e-12 |
| [tinycoatHighN104P3a16x1-t-qr](../results/subsets/columns/tinycoatHighN104P3a16x1-lu.csv.gz) | 16 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.55e-12 |
| [tinycoatHighN104P3a199x32-t-qr](../results/subsets/columns/tinycoatHighN104P3a199x32-lu.csv.gz) | 199..230 | 32 | 32 | 2 | 2 | 0 / 32 / 22 | 20 | 1.68e-12 |
| [tinycoatHighN104P3a199x32-w-qr](../results/subsets/columns/tinycoatHighN104P3a199x32-lu.csv.gz) | 199..230 | 32 | 32 | 2 | 2 | 0 / 32 / 42 | 42 | 1.89e-12 |
| [tinycoatHighN112P3a12x1-t-qr](../results/subsets/columns/tinycoatHighN112P3a12x1-lu.csv.gz) | 12 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.62e-12 |
| [tinycoatHighN112P3a12x1-w-qr](../results/subsets/columns/tinycoatHighN112P3a12x1-lu.csv.gz) | 12 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.82e-12 |
| [tinycoatHighN112P3a228x1-w-qr](../results/subsets/columns/tinycoatHighN112P3a228x1-lu.csv.gz) | 228 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.89e-12 |
| [tinycoatHighN112P3a202x32-t-qr](../results/subsets/columns/tinycoatHighN112P3a202x32-lu.csv.gz) | 202..233 | 32 | 32 | 2 | 2 | 0 / 32 / 19 | 15 | 1.79e-12 |
| [tinycoatHighN112P3a202x32-w-auto](../results/subsets/columns/tinycoatHighN112P3a202x32-lu.csv.gz) | 202..233 | 32 | 32 | 2 | 0 | 0 / 32 / 32 | 30 | 1.95e-12 |
| [tinycoatHighN112P3a202x32-w-qr](../results/subsets/columns/tinycoatHighN112P3a202x32-lu.csv.gz) | 202..233 | 32 | 32 | 2 | 2 | 0 / 32 / 25 | 14 | 1.92e-12 |
| [tinycoatHighN112P3a0x32-w-qr](../results/subsets/columns/tinycoatHighN112P3a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 30 | 27 | 1.84e-12 |
| [tinycoatHighN116P3a189x1-t-qr](../results/subsets/columns/tinycoatHighN116P3a189x1-lu.csv.gz) | 189 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 1 | 1.54e-12 |
| [tinycoatHighN116P3a189x1-w-qr](../results/subsets/columns/tinycoatHighN116P3a189x1-lu.csv.gz) | 189 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.69e-12 |
| [tinycoatHighN116P3a189x32-t-qr](../results/subsets/columns/tinycoatHighN116P3a189x32-lu.csv.gz) | 189..220 | 32 | 32 | 2 | 2 | 0 / 32 / 29 | 28 | 1.67e-12 |
| [tinycoatHighN116P3a189x32-w-qr](../results/subsets/columns/tinycoatHighN116P3a189x32-lu.csv.gz) | 189..220 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.74e-12 |
| [tinycoatHighN119P3a60x1-t-qr](../results/subsets/columns/tinycoatHighN119P3a60x1-lu.csv.gz) | 60 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.59e-12 |
| [tinycoatHighN119P3a60x1-w-qr](../results/subsets/columns/tinycoatHighN119P3a60x1-lu.csv.gz) | 60 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.89e-12 |
| [tinycoatHighN119P3a213x1-w-qr](../results/subsets/columns/tinycoatHighN119P3a213x1-lu.csv.gz) | 213 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.83e-12 |
| [tinycoatHighN119P3a32x32-t-qr](../results/subsets/columns/tinycoatHighN119P3a32x32-lu.csv.gz) | 32..63 | 32 | 32 | 2 | 2 | 0 / 32 / 32 | 32 | 1.6e-12 |
| [tinycoatHighN119P3a32x32-w-qr](../results/subsets/columns/tinycoatHighN119P3a32x32-lu.csv.gz) | 32..63 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.89e-12 |
| [tinycoatHighN119P3a182x32-w-qr](../results/subsets/columns/tinycoatHighN119P3a182x32-lu.csv.gz) | 182..213 | 32 | 32 | 2 | 2 | 0 / 32 / 20 | 12 | 1.83e-12 |
| [tinycoatHighN44P3a74x1-t-qr](../results/subsets/columns/tinycoatHighN44P3a74x1-lu.csv.gz) | 74 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.5e-13 |
| [tinycoatHighN44P3a274x1-w-qr](../results/subsets/columns/tinycoatHighN44P3a274x1-lu.csv.gz) | 274 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 7.56e-13 |
| [tinycoatHighN44P3a43x32-t-qr](../results/subsets/columns/tinycoatHighN44P3a43x32-lu.csv.gz) | 43..74 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 7.5e-13 |
| [tinycoatHighN44P3a243x32-w-qr](../results/subsets/columns/tinycoatHighN44P3a243x32-lu.csv.gz) | 243..274 | 32 | 32 | 2 | 2 | 0 / 0 / 31 | 18 | 7.56e-13 |
| [tinycoatHighN50P3a112x1-w-qr](../results/subsets/columns/tinycoatHighN50P3a112x1-lu.csv.gz) | 112 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 8.38e-13 |
| [tinycoatHighN50P3a108x32-w-auto](../results/subsets/columns/tinycoatHighN50P3a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 0 | 0 / 0 / 32 | 31 | 8.47e-13 |
| [tinycoatHighN50P3a108x32-w-qr](../results/subsets/columns/tinycoatHighN50P3a108x32-lu.csv.gz) | 108..139 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 8.49e-13 |
| [tinycoatHighN51P3a7x1-t-qr](../results/subsets/columns/tinycoatHighN51P3a7x1-lu.csv.gz) | 7 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 8.74e-13 |
| [tinycoatHighN51P3a0x32-t-qr](../results/subsets/columns/tinycoatHighN51P3a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 0 / 12 | 12 | 8.83e-13 |
| [tinycoatHighN54P3a269x1-t-qr](../results/subsets/columns/tinycoatHighN54P3a269x1-lu.csv.gz) | 269 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.06e-12 |
| [tinycoatHighN54P3a238x32-t-qr](../results/subsets/columns/tinycoatHighN54P3a238x32-lu.csv.gz) | 238..269 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.06e-12 |
| [tinycoatHighN55P3a303x1-t-qr](../results/subsets/columns/tinycoatHighN55P3a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.01e-12 |
| [tinycoatHighN55P3a303x1-w-qr](../results/subsets/columns/tinycoatHighN55P3a303x1-lu.csv.gz) | 303 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.02e-12 |
| [tinycoatHighN55P3a58x1-w-qr](../results/subsets/columns/tinycoatHighN55P3a58x1-lu.csv.gz) | 58 | 1 | 256 | 0 | 0 | 0 / 0 / 2 | 1 | 9.87e-13 |
| [tinycoatHighN55P3a52x32-w-auto](../results/subsets/columns/tinycoatHighN55P3a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 0 | 0 / 12 / 54 | 50 | 1.02e-12 |
| [tinycoatHighN55P3a52x32-w-qr](../results/subsets/columns/tinycoatHighN55P3a52x32-lu.csv.gz) | 52..83 | 32 | 32 | 2 | 2 | 0 / 16 / 54 | 50 | 1e-12 |
| [tinycoatHighN55P3a260x32-t-qr](../results/subsets/columns/tinycoatHighN55P3a260x32-lu.csv.gz) | 260..291 | 32 | 32 | 2 | 2 | 0 / 22 / 0 | 0 | 1.02e-12 |
| [tinycoatHighN56P3a244x1-w-qr](../results/subsets/columns/tinycoatHighN56P3a244x1-lu.csv.gz) | 244 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.13e-13 |
| [tinycoatHighN56P3a192x1-t-qr](../results/subsets/columns/tinycoatHighN56P3a192x1-lu.csv.gz) | 192 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.41e-13 |
| [tinycoatHighN56P3a204x32-t-qr](../results/subsets/columns/tinycoatHighN56P3a204x32-lu.csv.gz) | 204..235 | 32 | 32 | 2 | 2 | 0 / 0 / 10 | 2 | 9.53e-13 |
| [tinycoatHighN56P3a204x32-w-auto](../results/subsets/columns/tinycoatHighN56P3a204x32-lu.csv.gz) | 204..235 | 32 | 32 | 2 | 0 | 0 / 0 / 13 | 10 | 9.35e-13 |
| [tinycoatHighN56P3a204x32-w-qr](../results/subsets/columns/tinycoatHighN56P3a204x32-lu.csv.gz) | 204..235 | 32 | 32 | 2 | 2 | 0 / 0 / 21 | 15 | 9.35e-13 |
| [tinycoatHighN64P3a254x1-t-qr](../results/subsets/columns/tinycoatHighN64P3a254x1-lu.csv.gz) | 254 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.11e-12 |
| [tinycoatHighN64P3a254x1-w-qr](../results/subsets/columns/tinycoatHighN64P3a254x1-lu.csv.gz) | 254 | 1 | 256 | 0 | 0 | 0 / 0 / 1 | 1 | 9.05e-13 |
| [tinycoatHighN64P3a8x1-t-qr](../results/subsets/columns/tinycoatHighN64P3a8x1-lu.csv.gz) | 8 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.05e-12 |
| [tinycoatHighN64P3a223x32-t-qr](../results/subsets/columns/tinycoatHighN64P3a223x32-lu.csv.gz) | 223..254 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.11e-12 |
| [tinycoatHighN64P3a223x32-w-qr](../results/subsets/columns/tinycoatHighN64P3a223x32-lu.csv.gz) | 223..254 | 32 | 32 | 2 | 2 | 0 / 0 / 32 | 32 | 9.2e-13 |
| [tinycoatHighN64P3a0x32-t-qr](../results/subsets/columns/tinycoatHighN64P3a0x32-lu.csv.gz) | 0..31 | 32 | 32 | 2 | 2 | 0 / 32 / 27 | 27 | 1.07e-12 |
| [tinycoatHighN72P3a349x1-t-qr](../results/subsets/columns/tinycoatHighN72P3a349x1-lu.csv.gz) | 349 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.06e-12 |
| [tinycoatHighN72P3a230x1-w-qr](../results/subsets/columns/tinycoatHighN72P3a230x1-lu.csv.gz) | 230 | 1 | 256 | 0 | 0 | 0 / 1 / 0 | 0 | 1.02e-12 |
| [tinycoatHighN72P3a187x32-t-qr](../results/subsets/columns/tinycoatHighN72P3a187x32-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 2 | 0 / 7 / 22 | 21 | 1.01e-12 |
| [tinycoatHighN72P3a187x32-w-qr](../results/subsets/columns/tinycoatHighN72P3a187x32-lu.csv.gz) | 187..218 | 32 | 32 | 2 | 2 | 0 / 10 / 0 | 0 | 1.01e-12 |
| [tinycoatHighN80P3a199x1-t-qr](../results/subsets/columns/tinycoatHighN80P3a199x1-lu.csv.gz) | 199 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.02e-12 |
| [tinycoatHighN80P3a199x1-w-qr](../results/subsets/columns/tinycoatHighN80P3a199x1-lu.csv.gz) | 199 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.29e-12 |
| [tinycoatHighN80P3a168x32-t-qr](../results/subsets/columns/tinycoatHighN80P3a168x32-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 37 | 37 | 1.02e-12 |
| [tinycoatHighN80P3a168x32-w-auto](../results/subsets/columns/tinycoatHighN80P3a168x32-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 0 | 0 / 32 / 21 | 21 | 1.37e-12 |
| [tinycoatHighN80P3a168x32-w-qr](../results/subsets/columns/tinycoatHighN80P3a168x32-lu.csv.gz) | 168..199 | 32 | 32 | 2 | 2 | 0 / 32 / 21 | 21 | 1.32e-12 |
| [tinycoatHighN88P3a283x1-t-qr](../results/subsets/columns/tinycoatHighN88P3a283x1-lu.csv.gz) | 283 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.45e-12 |
| [tinycoatHighN88P3a283x1-w-qr](../results/subsets/columns/tinycoatHighN88P3a283x1-lu.csv.gz) | 283 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.58e-12 |
| [tinycoatHighN88P3a194x1-t-qr](../results/subsets/columns/tinycoatHighN88P3a194x1-lu.csv.gz) | 194 | 1 | 256 | 0 | 0 | 0 / 1 / 2 | 2 | 1.45e-12 |
| [tinycoatHighN88P3a203x32-t-qr](../results/subsets/columns/tinycoatHighN88P3a203x32-lu.csv.gz) | 203..234 | 32 | 32 | 2 | 2 | 0 / 32 / 29 | 26 | 1.48e-12 |
| [tinycoatHighN88P3a203x32-w-qr](../results/subsets/columns/tinycoatHighN88P3a203x32-lu.csv.gz) | 203..234 | 32 | 32 | 2 | 2 | 0 / 32 / 14 | 11 | 1.57e-12 |
| [tinycoatHighN88P3a271x32-w-auto](../results/subsets/columns/tinycoatHighN88P3a271x32-lu.csv.gz) | 271..302 | 32 | 32 | 2 | 0 | 0 / 32 / 61 | 57 | 1.6e-12 |
| [tinycoatHighN88P3a271x32-w-qr](../results/subsets/columns/tinycoatHighN88P3a271x32-lu.csv.gz) | 271..302 | 32 | 32 | 2 | 2 | 0 / 32 / 61 | 57 | 1.59e-12 |
| [tinycoatHighN96P3a188x1-t-qr](../results/subsets/columns/tinycoatHighN96P3a188x1-lu.csv.gz) | 188 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 1 | 1.36e-12 |
| [tinycoatHighN96P3a188x1-w-qr](../results/subsets/columns/tinycoatHighN96P3a188x1-lu.csv.gz) | 188 | 1 | 256 | 0 | 0 | 0 / 1 / 1 | 0 | 1.69e-12 |
| [tinycoatHighN96P3a198x32-t-qr](../results/subsets/columns/tinycoatHighN96P3a198x32-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 2 | 0 / 32 / 26 | 24 | 1.37e-12 |
| [tinycoatHighN96P3a198x32-w-qr](../results/subsets/columns/tinycoatHighN96P3a198x32-lu.csv.gz) | 198..229 | 32 | 32 | 2 | 2 | 0 / 32 / 0 | 0 | 1.77e-12 |

## windows

| Run | Angles | Count | Width | QR calls | Reduced proposals | P / E / F short | F parent | Peak E |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [coatHighShort246-s-auto](../results/subsets/columns/coatHighShort246-lu.csv.gz) | 246..277 | 32 | 32 | 2 | 0 | 0 / 32 / 32 | 32 | 2.89e-12 |
| [coatHighShort246-s-qr](../results/subsets/columns/coatHighShort246-lu.csv.gz) | 246..277 | 32 | 32 | 2 | 2 | 0 / 32 / 33 | 33 | 2.89e-12 |
| [coatHighShort251-s-auto](../results/subsets/columns/coatHighShort251-lu.csv.gz) | 251..282 | 32 | 32 | 2 | 0 | 0 / 32 / 34 | 34 | 2.89e-12 |
| [coatHighShort251-s-qr](../results/subsets/columns/coatHighShort251-lu.csv.gz) | 251..282 | 32 | 32 | 2 | 2 | 0 / 32 / 38 | 38 | 2.89e-12 |
| [coatHighShort256-s-auto](../results/subsets/columns/coatHighShort256-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 0 | 0 / 32 / 43 | 43 | 2.89e-12 |
| [coatHighShort256-s-qr](../results/subsets/columns/coatHighShort256-lu.csv.gz) | 256..287 | 32 | 32 | 2 | 2 | 0 / 32 / 43 | 43 | 2.89e-12 |
| [coatHighShort260-s-auto](../results/subsets/columns/coatHighShort260-lu.csv.gz) | 260..291 | 32 | 32 | 2 | 0 | 0 / 32 / 43 | 43 | 2.89e-12 |
| [coatHighShort260-s-qr](../results/subsets/columns/coatHighShort260-lu.csv.gz) | 260..291 | 32 | 32 | 2 | 2 | 0 / 32 / 47 | 47 | 2.89e-12 |
| [coatHighShort265-s-auto](../results/subsets/columns/coatHighShort265-lu.csv.gz) | 265..296 | 32 | 32 | 2 | 0 | 0 / 32 / 55 | 55 | 2.89e-12 |
| [coatHighShort265-s-qr](../results/subsets/columns/coatHighShort265-lu.csv.gz) | 265..296 | 32 | 32 | 2 | 2 | 0 / 32 / 52 | 52 | 2.89e-12 |
| [coatHighShort270-s-auto](../results/subsets/columns/coatHighShort270-lu.csv.gz) | 270..301 | 32 | 32 | 2 | 0 | 0 / 32 / 57 | 55 | 2.89e-12 |
| [coatHighShort270-s-qr](../results/subsets/columns/coatHighShort270-lu.csv.gz) | 270..301 | 32 | 32 | 2 | 2 | 0 / 32 / 57 | 55 | 2.89e-12 |
| [coatSkewHighShort138-s-auto](../results/subsets/columns/coatSkewHighShort138-lu.csv.gz) | 138..169 | 32 | 32 | 2 | 0 | 0 / 64 / 37 | 31 | 5.46e-12 |
| [coatSkewHighShort138-s-qr](../results/subsets/columns/coatSkewHighShort138-lu.csv.gz) | 138..169 | 32 | 32 | 2 | 2 | 0 / 64 / 39 | 33 | 5.43e-12 |
| [coatSkewHighShort140-s-auto](../results/subsets/columns/coatSkewHighShort140-lu.csv.gz) | 140..171 | 32 | 32 | 2 | 0 | 0 / 64 / 38 | 32 | 5.44e-12 |
| [coatSkewHighShort140-s-qr](../results/subsets/columns/coatSkewHighShort140-lu.csv.gz) | 140..171 | 32 | 32 | 2 | 2 | 0 / 64 / 39 | 33 | 5.44e-12 |
| [coatSkewHighShort143-s-auto](../results/subsets/columns/coatSkewHighShort143-lu.csv.gz) | 143..174 | 32 | 32 | 2 | 0 | 0 / 64 / 39 | 33 | 5.49e-12 |
| [coatSkewHighShort143-s-qr](../results/subsets/columns/coatSkewHighShort143-lu.csv.gz) | 143..174 | 32 | 32 | 2 | 2 | 0 / 64 / 39 | 33 | 5.49e-12 |
| [coatSkewHighShort145-s-auto](../results/subsets/columns/coatSkewHighShort145-lu.csv.gz) | 145..176 | 32 | 32 | 2 | 0 | 0 / 64 / 36 | 32 | 5.53e-12 |
| [coatSkewHighShort145-s-qr](../results/subsets/columns/coatSkewHighShort145-lu.csv.gz) | 145..176 | 32 | 32 | 2 | 2 | 0 / 64 / 37 | 33 | 5.52e-12 |
| [coatSkewHighShort147-s-auto](../results/subsets/columns/coatSkewHighShort147-lu.csv.gz) | 147..178 | 32 | 32 | 2 | 0 | 0 / 64 / 34 | 32 | 5.57e-12 |
| [coatSkewHighShort147-s-qr](../results/subsets/columns/coatSkewHighShort147-lu.csv.gz) | 147..178 | 32 | 32 | 2 | 2 | 0 / 64 / 35 | 33 | 5.56e-12 |
| [coatSkewHighShort149-s-auto](../results/subsets/columns/coatSkewHighShort149-lu.csv.gz) | 149..180 | 32 | 32 | 2 | 0 | 0 / 64 / 33 | 33 | 5.61e-12 |
| [coatSkewHighShort149-s-qr](../results/subsets/columns/coatSkewHighShort149-lu.csv.gz) | 149..180 | 32 | 32 | 2 | 2 | 0 / 64 / 33 | 33 | 5.61e-12 |
| [coatMixedShort128-s-auto](../results/subsets/columns/coatMixedShort128-lu.csv.gz) | 128..159 | 32 | 32 | 2 | 0 | 0 / 64 / 49 | 17 | 6.05e-12 |
| [coatMixedShort128-s-qr](../results/subsets/columns/coatMixedShort128-lu.csv.gz) | 128..159 | 32 | 32 | 2 | 2 | 0 / 64 / 49 | 17 | 6.05e-12 |
| [coatMixedShort131-s-auto](../results/subsets/columns/coatMixedShort131-lu.csv.gz) | 131..162 | 32 | 32 | 2 | 0 | 0 / 64 / 50 | 18 | 6e-12 |
| [coatMixedShort131-s-qr](../results/subsets/columns/coatMixedShort131-lu.csv.gz) | 131..162 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 16 | 6e-12 |
| [coatMixedShort135-s-auto](../results/subsets/columns/coatMixedShort135-lu.csv.gz) | 135..166 | 32 | 32 | 2 | 0 | 0 / 64 / 51 | 19 | 5.93e-12 |
| [coatMixedShort135-s-qr](../results/subsets/columns/coatMixedShort135-lu.csv.gz) | 135..166 | 32 | 32 | 2 | 2 | 0 / 64 / 48 | 16 | 5.93e-12 |
| [coatMixedShort138-s-auto](../results/subsets/columns/coatMixedShort138-lu.csv.gz) | 138..169 | 32 | 32 | 2 | 0 | 0 / 64 / 30 | 10 | 5.88e-12 |
| [coatMixedShort138-s-qr](../results/subsets/columns/coatMixedShort138-lu.csv.gz) | 138..169 | 32 | 32 | 2 | 2 | 0 / 64 / 36 | 16 | 5.88e-12 |
| [coatMixedShort141-s-auto](../results/subsets/columns/coatMixedShort141-lu.csv.gz) | 141..172 | 32 | 32 | 2 | 0 | 0 / 64 / 36 | 23 | 5.83e-12 |
| [coatMixedShort141-s-qr](../results/subsets/columns/coatMixedShort141-lu.csv.gz) | 141..172 | 32 | 32 | 2 | 2 | 0 / 64 / 30 | 17 | 5.83e-12 |
| [coatMixedShort144-s-auto](../results/subsets/columns/coatMixedShort144-lu.csv.gz) | 144..175 | 32 | 32 | 2 | 0 | 0 / 64 / 25 | 18 | 5.77e-12 |
| [coatMixedShort144-s-qr](../results/subsets/columns/coatMixedShort144-lu.csv.gz) | 144..175 | 32 | 32 | 2 | 2 | 0 / 64 / 27 | 20 | 5.77e-12 |
