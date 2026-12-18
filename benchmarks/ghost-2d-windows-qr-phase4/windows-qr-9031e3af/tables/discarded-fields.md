# Offline projection of discarded HH batches

[Interpretation](../AIRFOIL.md) · [Method](../METHOD.md) · [Trial comparison](../results/attempts/discarded.csv.gz) · [Projected fields](../results/attempts/projected_fields.csv.gz) · [Hashes](../results/attempts/projection.csv)

Each row covers the first 256 HH directions. The original solver rejected the trial and retried the whole batch. The offline diagnostic rebuilds the incident and observation maps, requires the original mesh, exact RHS and exact field of the delivered retry, then projects the saved discarded coefficients independently. F uses the full 361-angle dense HH peak. Δ is the largest absolute difference of the two complex fields divided by that peak. The last column counts trial columns failing any dense audit. No discarded result enters a solve or timing.

| Run | Native misses | Trial P | Trial E | Trial F | Retry F | Δ | Dense misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| air9t4-s-auto | 25 | 7.0145e-14 | 7.2131e-14 | 2.9019e-12 | 1.4429e-12 | 2.2371e-12 | 0 |
| air9t4-w-auto | 25 | 2.7934e-14 | 4.4642e-14 | 2.5462e-12 | 8.4488e-13 | 2.2372e-12 | 0 |
| air8t4-s-auto | 5 | 6.8047e-14 | 7.4673e-14 | 4.2815e-12 | 2.1774e-12 | 2.9832e-12 | 0 |
| air8t4-w-auto | 5 | 4.0162e-14 | 4.8898e-14 | 3.831e-12 | 1.3545e-12 | 2.9832e-12 | 0 |
| air10t4-s-auto | 17 | 3.5927e-14 | 8.3397e-14 | 3.5386e-12 | 1.4201e-12 | 3.4216e-12 | 0 |
| air10t4-w-auto | 17 | 1.4805e-13 | 4.1452e-14 | 3.5602e-12 | 3.8799e-13 | 3.4213e-12 | 0 |
