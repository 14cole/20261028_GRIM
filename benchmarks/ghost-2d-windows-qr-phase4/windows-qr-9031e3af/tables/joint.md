# Accuracy and cost on the same requests

[Reading the results](../PERFORMANCE.md) · [Full precision](../results/joint.csv) · [Per-stage costs](stages.md) · [Per-channel limits](channels.md)

Miss counts use the union of the three limits per column in separate instrumented captures. New counts previously passing directions that now fail at least one limit. Cleared counts the reverse. Max F uses the larger of the two independently normalized channel peaks. Times and peak working set report the median change over all matched clean processes. A negative percentage means a reduction. Exact counts the timed fields matching their own capture across both arms. A matching field alone cannot prove identical coefficients. Select either run for all its angle records, including other fits on that mesh.


## 20 · principal

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| main1-activate | [switch1-w-idle](../results/columns/switch1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 245 → 0 | 0 / 245 | 4.46e-11 → 4.461e-11 | -0.20% | -0.32% | +0.07% | 8/8 |
| main1-cost | [switch1-t-qr](../results/columns/switch1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.012e-12 → 4.461e-11 | -37.63% | -39.77% | -4.44% | 16/16 |
| main1-costAuto | [main1-t-auto](../results/columns/main1-lu.csv.gz) → [main1-w-auto](../results/columns/main1-lu.csv.gz) | 202 → 245 | 43 / 0 | 3.421e-11 → 4.46e-11 | -37.72% | -39.85% | -4.41% | 8/8 |
| main1-costOff | [main1-t-off](../results/columns/main1-lu.csv.gz) → [main1-w-off](../results/columns/main1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.015e-12 → 4.461e-11 | -35.45% | -37.32% | -4.12% | 8/8 |
| main1-default | [main1-s-auto](../results/columns/main1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 722 → 0 | 0 / 722 | 3.753e-11 → 4.461e-11 | +3.53% | +3.85% | +0.65% | 16/16 |
| main1-disabled | [main1-w-auto](../results/columns/main1-lu.csv.gz) → [switch1-w-idle](../results/columns/switch1-lu.csv.gz) | 245 → 245 | 0 / 0 | 4.46e-11 → 4.46e-11 | -0.09% | -0.05% | +0.12% | 8/8 |
| main1-extraTight | [switch1-s-qr](../results/columns/switch1-lu.csv.gz) → [switch1-t-qr](../results/columns/switch1-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 2.012e-12 | +66.45% | +72.91% | +5.47% | 8/8 |
| main1-fitAuto | [main1-s-auto](../results/columns/main1-lu.csv.gz) → [main1-w-auto](../results/columns/main1-lu.csv.gz) | 722 → 245 | 0 / 477 | 3.753e-11 → 4.46e-11 | +3.31% | +3.80% | +0.84% | 8/8 |
| main1-fitOff | [main1-s-off](../results/columns/main1-lu.csv.gz) → [main1-w-off](../results/columns/main1-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 4.461e-11 | +3.39% | +3.70% | +0.60% | 8/8 |
| main1-fitQR | [switch1-s-qr](../results/columns/switch1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 4.461e-11 | +3.75% | +4.11% | +0.74% | 16/16 |
| main1-sQR | [main1-s-auto](../results/columns/main1-lu.csv.gz) → [switch1-s-qr](../results/columns/switch1-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 1.801e-11 | -0.19% | -0.24% | +0.16% | 16/16 |
| main1-sRhs | [main1-s-off](../results/columns/main1-lu.csv.gz) → [main1-s-auto](../results/columns/main1-lu.csv.gz) | 722 → 722 | 0 / 0 | 1.801e-11 → 3.753e-11 | -10.26% | -11.19% | -5.62% | 8/8 |
| main1-tQR | [main1-t-auto](../results/columns/main1-lu.csv.gz) → [switch1-t-qr](../results/columns/switch1-lu.csv.gz) | 202 → 0 | 0 / 202 | 3.421e-11 → 2.012e-12 | -0.34% | -0.32% | -0.19% | 16/16 |
| main1-tRhs | [main1-t-off](../results/columns/main1-lu.csv.gz) → [switch1-t-qr](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.015e-12 → 2.012e-12 | -6.56% | -6.93% | -5.34% | 8/8 |
| main1-wQR | [main1-w-auto](../results/columns/main1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 245 → 0 | 0 / 245 | 4.46e-11 → 4.461e-11 | -0.35% | -0.33% | +0.08% | 16/16 |
| main1-wRhs | [main1-w-off](../results/columns/main1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | -10.26% | -11.15% | -5.36% | 8/8 |
| main4-activate | [switch4-w-idle](../results/columns/switch4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 245 → 0 | 0 / 245 | 4.46e-11 → 4.461e-11 | -0.19% | -0.20% | +0.04% | 8/8 |
| main4-cost | [switch4-t-qr](../results/columns/switch4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.011e-12 → 4.461e-11 | -31.75% | -34.77% | -20.63% | 16/16 |
| main4-costAuto | [main4-t-auto](../results/columns/main4-lu.csv.gz) → [main4-w-auto](../results/columns/main4-lu.csv.gz) | 202 → 245 | 43 / 0 | 3.421e-11 → 4.46e-11 | -31.19% | -34.09% | -21.16% | 8/8 |
| main4-costOff | [main4-t-off](../results/columns/main4-lu.csv.gz) → [main4-w-off](../results/columns/main4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.013e-12 → 4.461e-11 | -29.57% | -32.14% | -16.73% | 8/8 |
| main4-default | [main4-s-auto](../results/columns/main4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 722 → 0 | 0 / 722 | 3.753e-11 → 4.461e-11 | +3.91% | +4.44% | +0.55% | 16/16 |
| main4-disabled | [main4-w-auto](../results/columns/main4-lu.csv.gz) → [switch4-w-idle](../results/columns/switch4-lu.csv.gz) | 245 → 245 | 0 / 0 | 4.46e-11 → 4.46e-11 | -0.34% | -0.36% | -0.11% | 8/8 |
| main4-extraTight | [switch4-s-qr](../results/columns/switch4-lu.csv.gz) → [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 2.011e-12 | +52.48% | +60.39% | +27.37% | 8/8 |
| main4-fitAuto | [main4-s-auto](../results/columns/main4-lu.csv.gz) → [main4-w-auto](../results/columns/main4-lu.csv.gz) | 722 → 245 | 0 / 477 | 3.753e-11 → 4.46e-11 | +3.81% | +4.42% | +0.70% | 8/8 |
| main4-fitOff | [main4-s-off](../results/columns/main4-lu.csv.gz) → [main4-w-off](../results/columns/main4-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 4.461e-11 | +4.06% | +4.71% | +1.10% | 8/8 |
| main4-fitQR | [switch4-s-qr](../results/columns/switch4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.801e-11 → 4.461e-11 | +3.85% | +4.36% | +0.82% | 16/16 |
| main4-sQR | [main4-s-auto](../results/columns/main4-lu.csv.gz) → [switch4-s-qr](../results/columns/switch4-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 1.801e-11 | +0.06% | +0.02% | -0.10% | 16/16 |
| main4-sRhs | [main4-s-off](../results/columns/main4-lu.csv.gz) → [main4-s-auto](../results/columns/main4-lu.csv.gz) | 722 → 722 | 0 / 0 | 1.801e-11 → 3.753e-11 | -9.85% | -11.05% | -5.31% | 8/8 |
| main4-tQR | [main4-t-auto](../results/columns/main4-lu.csv.gz) → [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 202 → 0 | 0 / 202 | 3.421e-11 → 2.011e-12 | -0.46% | -0.42% | +1.03% | 16/16 |
| main4-tRhs | [main4-t-off](../results/columns/main4-lu.csv.gz) → [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.013e-12 → 2.011e-12 | -6.96% | -7.52% | -0.03% | 8/8 |
| main4-wQR | [main4-w-auto](../results/columns/main4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 245 → 0 | 0 / 245 | 4.46e-11 → 4.461e-11 | -0.08% | -0.08% | +0.09% | 16/16 |
| main4-wRhs | [main4-w-off](../results/columns/main4-lu.csv.gz) → [switch4-w-qr](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | -9.36% | -10.62% | -5.68% | 8/8 |

## 21 · coatings

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| coat1-cost | [coat1-t-qr](../results/columns/coat1-lu.csv.gz) → [coat1-w-qr](../results/columns/coat1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.588e-13 → 8.889e-13 | -3.03% | -4.08% | -0.26% | 8/8 |
| coat1-default | [coat1-s-auto](../results/columns/coat1-lu.csv.gz) → [coat1-w-qr](../results/columns/coat1-lu.csv.gz) | 361 → 0 | 0 / 361 | 7.43e-12 → 8.889e-13 | +1.68% | +1.93% | -0.35% | 8/8 |
| coat1-fitQR | [coat1-s-qr](../results/columns/coat1-lu.csv.gz) → [coat1-w-qr](../results/columns/coat1-lu.csv.gz) | 361 → 0 | 0 / 361 | 2.234e-12 → 8.889e-13 | +0.61% | +1.08% | +0.35% | 8/8 |
| coat1-wQR | [coat1-w-auto](../results/columns/coat1-lu.csv.gz) → [coat1-w-qr](../results/columns/coat1-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.652e-12 → 8.889e-13 | +0.50% | +0.50% | -0.18% | 8/8 |
| coat4-cost | [coat4-t-qr](../results/columns/coat4-lu.csv.gz) → [coat4-w-qr](../results/columns/coat4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.592e-13 → 8.909e-13 | -2.94% | -4.52% | -1.61% | 8/8 |
| coat4-default | [coat4-s-auto](../results/columns/coat4-lu.csv.gz) → [coat4-w-qr](../results/columns/coat4-lu.csv.gz) | 361 → 0 | 0 / 361 | 7.432e-12 → 8.909e-13 | +0.11% | +0.08% | +1.48% | 8/8 |
| coat4-fitQR | [coat4-s-qr](../results/columns/coat4-lu.csv.gz) → [coat4-w-qr](../results/columns/coat4-lu.csv.gz) | 361 → 0 | 0 / 361 | 2.238e-12 → 8.909e-13 | +0.14% | +0.81% | +0.21% | 8/8 |
| coat4-wQR | [coat4-w-auto](../results/columns/coat4-lu.csv.gz) → [coat4-w-qr](../results/columns/coat4-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.653e-12 → 8.909e-13 | -0.78% | -0.93% | +0.43% | 8/8 |
| coatHigh1-cost | [coatHigh1-t-qr](../results/columns/coatHigh1-lu.csv.gz) → [coatHigh1-w-qr](../results/columns/coatHigh1-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.797e-12 → 1.605e-11 | -1.85% | -2.43% | -0.20% | 8/8 |
| coatHigh1-default | [coatHigh1-s-auto](../results/columns/coatHigh1-lu.csv.gz) → [coatHigh1-w-qr](../results/columns/coatHigh1-lu.csv.gz) | 512 → 0 | 0 / 512 | 1.947e-10 → 1.605e-11 | +2.11% | +2.71% | +0.20% | 8/8 |
| coatHigh1-fitQR | [coatHigh1-s-qr](../results/columns/coatHigh1-lu.csv.gz) → [coatHigh1-w-qr](../results/columns/coatHigh1-lu.csv.gz) | 512 → 0 | 0 / 512 | 1.947e-10 → 1.605e-11 | +2.30% | +3.01% | +0.32% | 8/8 |
| coatHigh1-wQR | [coatHigh1-w-auto](../results/columns/coatHigh1-lu.csv.gz) → [coatHigh1-w-qr](../results/columns/coatHigh1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.983e-11 → 1.605e-11 | -0.11% | -0.05% | -0.35% | 8/8 |
| coatHigh4-cost | [coatHigh4-t-qr](../results/columns/coatHigh4-lu.csv.gz) → [coatHigh4-w-qr](../results/columns/coatHigh4-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.82e-12 → 1.594e-11 | -0.72% | -1.04% | +0.04% | 8/8 |
| coatHigh4-default | [coatHigh4-s-auto](../results/columns/coatHigh4-lu.csv.gz) → [coatHigh4-w-qr](../results/columns/coatHigh4-lu.csv.gz) | 512 → 0 | 0 / 512 | 1.947e-10 → 1.594e-11 | +2.72% | +3.59% | -0.19% | 8/8 |
| coatHigh4-fitQR | [coatHigh4-s-qr](../results/columns/coatHigh4-lu.csv.gz) → [coatHigh4-w-qr](../results/columns/coatHigh4-lu.csv.gz) | 512 → 0 | 0 / 512 | 1.947e-10 → 1.594e-11 | +2.33% | +3.28% | +1.09% | 8/8 |
| coatHigh4-wQR | [coatHigh4-w-auto](../results/columns/coatHigh4-lu.csv.gz) → [coatHigh4-w-qr](../results/columns/coatHigh4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.978e-11 → 1.594e-11 | +0.14% | +0.14% | -2.55% | 8/8 |
| coatIBC1-cost | [coatIBC1-t-qr](../results/columns/coatIBC1-lu.csv.gz) → [coatIBC1-w-qr](../results/columns/coatIBC1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.502e-13 → 3.673e-13 | -4.17% | -5.53% | -0.63% | 8/8 |
| coatIBC1-default | [coatIBC1-s-auto](../results/columns/coatIBC1-lu.csv.gz) → [coatIBC1-w-qr](../results/columns/coatIBC1-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.623e-13 → 3.673e-13 | +1.19% | +1.17% | -0.05% | 8/8 |
| coatIBC1-fitQR | [coatIBC1-s-qr](../results/columns/coatIBC1-lu.csv.gz) → [coatIBC1-w-qr](../results/columns/coatIBC1-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.623e-13 → 3.673e-13 | +0.55% | +0.83% | +0.33% | 8/8 |
| coatIBC1-wQR | [coatIBC1-w-auto](../results/columns/coatIBC1-lu.csv.gz) → [coatIBC1-w-qr](../results/columns/coatIBC1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.673e-13 → 3.673e-13 | +0.12% | +0.04% | -0.38% | 8/8 |
| coatIBC4-cost | [coatIBC4-t-qr](../results/columns/coatIBC4-lu.csv.gz) → [coatIBC4-w-qr](../results/columns/coatIBC4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.556e-13 → 3.617e-13 | -2.74% | -3.96% | -0.10% | 8/8 |
| coatIBC4-default | [coatIBC4-s-auto](../results/columns/coatIBC4-lu.csv.gz) → [coatIBC4-w-qr](../results/columns/coatIBC4-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.702e-13 → 3.617e-13 | +0.97% | +1.38% | +0.83% | 8/8 |
| coatIBC4-fitQR | [coatIBC4-s-qr](../results/columns/coatIBC4-lu.csv.gz) → [coatIBC4-w-qr](../results/columns/coatIBC4-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.702e-13 → 3.617e-13 | +0.08% | +0.82% | +0.13% | 8/8 |
| coatIBC4-wQR | [coatIBC4-w-auto](../results/columns/coatIBC4-lu.csv.gz) → [coatIBC4-w-qr](../results/columns/coatIBC4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.617e-13 → 3.617e-13 | +0.38% | +0.44% | -0.65% | 8/8 |
| coatMag1-cost | [coatMag1-t-qr](../results/columns/coatMag1-lu.csv.gz) → [coatMag1-w-qr](../results/columns/coatMag1-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.079e-13 → 1.038e-12 | -3.47% | -4.64% | -0.34% | 8/8 |
| coatMag1-default | [coatMag1-s-auto](../results/columns/coatMag1-lu.csv.gz) → [coatMag1-w-qr](../results/columns/coatMag1-lu.csv.gz) | 361 → 0 | 0 / 361 | 1.006e-11 → 1.038e-12 | +0.95% | +1.47% | +0.53% | 8/8 |
| coatMag1-fitQR | [coatMag1-s-qr](../results/columns/coatMag1-lu.csv.gz) → [coatMag1-w-qr](../results/columns/coatMag1-lu.csv.gz) | 361 → 0 | 0 / 361 | 2.274e-12 → 1.038e-12 | +0.72% | +1.19% | +0.39% | 8/8 |
| coatMag1-wQR | [coatMag1-w-auto](../results/columns/coatMag1-lu.csv.gz) → [coatMag1-w-qr](../results/columns/coatMag1-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.345e-12 → 1.038e-12 | +0.13% | +0.34% | +0.00% | 8/8 |
| coatMag4-cost | [coatMag4-t-qr](../results/columns/coatMag4-lu.csv.gz) → [coatMag4-w-qr](../results/columns/coatMag4-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.136e-13 → 1.015e-12 | -3.07% | -4.57% | -0.75% | 8/8 |
| coatMag4-default | [coatMag4-s-auto](../results/columns/coatMag4-lu.csv.gz) → [coatMag4-w-qr](../results/columns/coatMag4-lu.csv.gz) | 361 → 0 | 0 / 361 | 1.006e-11 → 1.015e-12 | +0.87% | +1.05% | +0.57% | 8/8 |
| coatMag4-fitQR | [coatMag4-s-qr](../results/columns/coatMag4-lu.csv.gz) → [coatMag4-w-qr](../results/columns/coatMag4-lu.csv.gz) | 361 → 0 | 0 / 361 | 2.28e-12 → 1.015e-12 | +1.24% | +2.03% | -0.91% | 8/8 |
| coatMag4-wQR | [coatMag4-w-auto](../results/columns/coatMag4-lu.csv.gz) → [coatMag4-w-qr](../results/columns/coatMag4-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.35e-12 → 1.015e-12 | -0.31% | -0.64% | -0.41% | 8/8 |
| coatSkew1-cost | [coatSkew1-t-qr](../results/columns/coatSkew1-lu.csv.gz) → [coatSkew1-w-qr](../results/columns/coatSkew1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.68e-13 → 5.073e-13 | -3.26% | -4.35% | -0.16% | 8/8 |
| coatSkew1-default | [coatSkew1-s-auto](../results/columns/coatSkew1-lu.csv.gz) → [coatSkew1-w-qr](../results/columns/coatSkew1-lu.csv.gz) | 263 → 0 | 0 / 263 | 4.726e-12 → 5.073e-13 | +1.42% | +1.98% | +0.04% | 8/8 |
| coatSkew1-fitQR | [coatSkew1-s-qr](../results/columns/coatSkew1-lu.csv.gz) → [coatSkew1-w-qr](../results/columns/coatSkew1-lu.csv.gz) | 263 → 0 | 0 / 263 | 3.135e-12 → 5.073e-13 | +1.68% | +2.40% | +0.31% | 8/8 |
| coatSkew1-wQR | [coatSkew1-w-auto](../results/columns/coatSkew1-lu.csv.gz) → [coatSkew1-w-qr](../results/columns/coatSkew1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.726e-12 → 5.073e-13 | -0.15% | -0.46% | +0.05% | 8/8 |
| coatSkew4-cost | [coatSkew4-t-qr](../results/columns/coatSkew4-lu.csv.gz) → [coatSkew4-w-qr](../results/columns/coatSkew4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.692e-13 → 5.182e-13 | -3.10% | -4.93% | +1.03% | 8/8 |
| coatSkew4-default | [coatSkew4-s-auto](../results/columns/coatSkew4-lu.csv.gz) → [coatSkew4-w-qr](../results/columns/coatSkew4-lu.csv.gz) | 263 → 0 | 0 / 263 | 4.727e-12 → 5.182e-13 | +1.66% | +2.40% | +0.93% | 8/8 |
| coatSkew4-fitQR | [coatSkew4-s-qr](../results/columns/coatSkew4-lu.csv.gz) → [coatSkew4-w-qr](../results/columns/coatSkew4-lu.csv.gz) | 263 → 0 | 0 / 263 | 3.137e-12 → 5.182e-13 | +1.54% | +2.20% | +1.03% | 8/8 |
| coatSkew4-wQR | [coatSkew4-w-auto](../results/columns/coatSkew4-lu.csv.gz) → [coatSkew4-w-qr](../results/columns/coatSkew4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.726e-12 → 5.182e-13 | -0.23% | -0.56% | +1.23% | 8/8 |

## 22 · heldout

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| coatHighP3-cost | [coatHighP3-t-qr](../results/columns/coatHighP3-lu.csv.gz) → [coatHighP3-w-qr](../results/columns/coatHighP3-lu.csv.gz) | 500 → 510 | 65 / 55 | 1.801e-10 → 2.287e-10 | -26.87% | -30.42% | -11.47% | 8/8 |
| coatHighP3-default | [coatHighP3-s-auto](../results/columns/coatHighP3-lu.csv.gz) → [coatHighP3-w-qr](../results/columns/coatHighP3-lu.csv.gz) | 722 → 510 | 0 / 212 | 1.542e-09 → 2.287e-10 | +3.46% | +4.09% | +0.99% | 8/8 |
| coatHighP3-fitQR | [coatHighP3-s-qr](../results/columns/coatHighP3-lu.csv.gz) → [coatHighP3-w-qr](../results/columns/coatHighP3-lu.csv.gz) | 722 → 510 | 0 / 212 | 1.537e-09 → 2.287e-10 | +3.58% | +4.48% | +0.98% | 8/8 |
| coatHighP3-wQR | [coatHighP3-w-auto](../results/columns/coatHighP3-lu.csv.gz) → [coatHighP3-w-qr](../results/columns/coatHighP3-lu.csv.gz) | 510 → 510 | 0 / 0 | 2.287e-10 → 2.287e-10 | -0.31% | -0.41% | +0.09% | 8/8 |
| coatMixedt4-cost | [coatMixedt4-t-qr](../results/columns/coatMixedt4-lu.csv.gz) → [coatMixedt4-w-qr](../results/columns/coatMixedt4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.652e-11 → 7.821e-11 | -5.15% | -7.21% | -0.19% | 8/8 |
| coatMixedt4-default | [coatMixedt4-s-auto](../results/columns/coatMixedt4-lu.csv.gz) → [coatMixedt4-w-qr](../results/columns/coatMixedt4-lu.csv.gz) | 722 → 0 | 0 / 722 | 3.421e-10 → 7.821e-11 | +0.08% | +0.41% | -0.08% | 8/8 |
| coatMixedt4-fitQR | [coatMixedt4-s-qr](../results/columns/coatMixedt4-lu.csv.gz) → [coatMixedt4-w-qr](../results/columns/coatMixedt4-lu.csv.gz) | 722 → 0 | 0 / 722 | 3.418e-10 → 7.821e-11 | -0.13% | +0.01% | +0.68% | 8/8 |
| coatMixedt4-wQR | [coatMixedt4-w-auto](../results/columns/coatMixedt4-lu.csv.gz) → [coatMixedt4-w-qr](../results/columns/coatMixedt4-lu.csv.gz) | 0 → 0 | 0 / 0 | 7.821e-11 → 7.821e-11 | +0.12% | +0.21% | -0.02% | 8/8 |
| coatOffsett4-cost | [coatOffsett4-t-qr](../results/columns/coatOffsett4-lu.csv.gz) → [coatOffsett4-w-qr](../results/columns/coatOffsett4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.034e-13 → 2.314e-12 | -5.65% | -7.84% | -0.96% | 8/8 |
| coatOffsett4-default | [coatOffsett4-s-auto](../results/columns/coatOffsett4-lu.csv.gz) → [coatOffsett4-w-qr](../results/columns/coatOffsett4-lu.csv.gz) | 361 → 0 | 0 / 361 | 1.348e-11 → 2.314e-12 | +3.67% | +5.20% | +0.00% | 8/8 |
| coatOffsett4-fitQR | [coatOffsett4-s-qr](../results/columns/coatOffsett4-lu.csv.gz) → [coatOffsett4-w-qr](../results/columns/coatOffsett4-lu.csv.gz) | 361 → 0 | 0 / 361 | 7.229e-12 → 2.314e-12 | +3.34% | +4.49% | +0.27% | 8/8 |
| coatOffsett4-wQR | [coatOffsett4-w-auto](../results/columns/coatOffsett4-lu.csv.gz) → [coatOffsett4-w-qr](../results/columns/coatOffsett4-lu.csv.gz) | 16 → 0 | 0 / 16 | 1.112e-11 → 2.314e-12 | -0.66% | -0.59% | -0.18% | 8/8 |
| coatP3-cost | [coatP3-t-qr](../results/columns/coatP3-lu.csv.gz) → [coatP3-w-qr](../results/columns/coatP3-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.279e-12 → 1.533e-11 | -12.21% | -14.10% | -1.57% | 8/8 |
| coatP3-default | [coatP3-s-auto](../results/columns/coatP3-lu.csv.gz) → [coatP3-w-qr](../results/columns/coatP3-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.492e-11 → 1.533e-11 | +3.80% | +4.58% | +0.89% | 8/8 |
| coatP3-fitQR | [coatP3-s-qr](../results/columns/coatP3-lu.csv.gz) → [coatP3-w-qr](../results/columns/coatP3-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.489e-11 → 1.533e-11 | +3.57% | +4.27% | +0.64% | 8/8 |
| coatP3-wQR | [coatP3-w-auto](../results/columns/coatP3-lu.csv.gz) → [coatP3-w-qr](../results/columns/coatP3-lu.csv.gz) | 282 → 0 | 0 / 282 | 1.533e-11 → 1.533e-11 | -0.31% | -0.45% | +0.27% | 8/8 |
| coatSkewHight4-cost | [coatSkewHight4-t-qr](../results/columns/coatSkewHight4-lu.csv.gz) → [coatSkewHight4-w-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.249e-11 → 3.281e-11 | -6.12% | -8.24% | -0.52% | 8/8 |
| coatSkewHight4-default | [coatSkewHight4-s-auto](../results/columns/coatSkewHight4-lu.csv.gz) → [coatSkewHight4-w-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 722 → 0 | 0 / 722 | 2.79e-10 → 3.281e-11 | +0.18% | +0.62% | -0.83% | 8/8 |
| coatSkewHight4-fitQR | [coatSkewHight4-s-qr](../results/columns/coatSkewHight4-lu.csv.gz) → [coatSkewHight4-w-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 722 → 0 | 0 / 722 | 2.785e-10 → 3.281e-11 | +1.26% | +1.76% | -0.16% | 8/8 |
| coatSkewHight4-wQR | [coatSkewHight4-w-auto](../results/columns/coatSkewHight4-lu.csv.gz) → [coatSkewHight4-w-qr](../results/columns/coatSkewHight4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.281e-11 → 3.281e-11 | +0.05% | -0.23% | -0.00% | 8/8 |
| coatSkewP2-cost | [coatSkewP2-t-qr](../results/columns/coatSkewP2-lu.csv.gz) → [coatSkewP2-w-qr](../results/columns/coatSkewP2-lu.csv.gz) | 0 → 0 | 0 / 0 | 7.044e-13 → 2.477e-12 | -4.67% | -6.42% | +0.14% | 8/8 |
| coatSkewP2-default | [coatSkewP2-s-auto](../results/columns/coatSkewP2-lu.csv.gz) → [coatSkewP2-w-qr](../results/columns/coatSkewP2-lu.csv.gz) | 361 → 0 | 0 / 361 | 7.504e-12 → 2.477e-12 | +3.06% | +4.08% | +0.81% | 8/8 |
| coatSkewP2-fitQR | [coatSkewP2-s-qr](../results/columns/coatSkewP2-lu.csv.gz) → [coatSkewP2-w-qr](../results/columns/coatSkewP2-lu.csv.gz) | 361 → 0 | 0 / 361 | 6.487e-12 → 2.477e-12 | +2.77% | +3.48% | +1.01% | 8/8 |
| coatSkewP2-wQR | [coatSkewP2-w-auto](../results/columns/coatSkewP2-lu.csv.gz) → [coatSkewP2-w-qr](../results/columns/coatSkewP2-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.067e-12 → 2.477e-12 | -0.12% | +0.20% | +0.05% | 8/8 |

## 23 · full

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| bodies100mmt4-default | [bodies100mmt4-s-auto](../results/columns/bodies100mmt4-lu.csv.gz) → [bodies100mmt4-w-qr](../results/columns/bodies100mmt4-lu.csv.gz) | 713 → 0 | 0 / 713 | 8.126e-12 → 1.574e-12 | -2.88% | -3.35% | +1.69% | 8/8 |
| bodies100mmt4-fitQR | [bodies100mmt4-s-qr](../results/columns/bodies100mmt4-lu.csv.gz) → [bodies100mmt4-w-qr](../results/columns/bodies100mmt4-lu.csv.gz) | 713 → 0 | 0 / 713 | 8.126e-12 → 1.574e-12 | -2.82% | -3.56% | +1.56% | 8/8 |
| bodies100mmt4-wQR | [bodies100mmt4-w-auto](../results/columns/bodies100mmt4-lu.csv.gz) → [bodies100mmt4-w-qr](../results/columns/bodies100mmt4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.574e-12 → 1.574e-12 | +0.71% | +0.88% | +0.02% | 8/8 |
| bodies600t4-default | [bodies600t4-s-auto](../results/columns/bodies600t4-lu.csv.gz) → [bodies600t4-w-qr](../results/columns/bodies600t4-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.478e-11 → 2.816e-12 | -0.75% | -0.95% | +1.40% | 8/8 |
| bodies600t4-fitQR | [bodies600t4-s-qr](../results/columns/bodies600t4-lu.csv.gz) → [bodies600t4-w-qr](../results/columns/bodies600t4-lu.csv.gz) | 722 → 0 | 0 / 722 | 1.478e-11 → 2.816e-12 | -1.22% | -1.39% | +1.30% | 8/8 |
| bodies600t4-wQR | [bodies600t4-w-auto](../results/columns/bodies600t4-lu.csv.gz) → [bodies600t4-w-qr](../results/columns/bodies600t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.816e-12 → 2.816e-12 | -0.26% | -0.45% | -0.06% | 8/8 |
| magnetict4-default | [magnetict4-s-auto](../results/columns/magnetict4-lu.csv.gz) → [magnetict4-w-qr](../results/columns/magnetict4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.948e-12 → 2.76e-12 | -0.48% | -1.13% | +0.41% | 8/8 |
| magnetict4-fitQR | [magnetict4-s-qr](../results/columns/magnetict4-lu.csv.gz) → [magnetict4-w-qr](../results/columns/magnetict4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.948e-12 → 2.76e-12 | -0.82% | -1.15% | +0.60% | 8/8 |
| magnetict4-wQR | [magnetict4-w-auto](../results/columns/magnetict4-lu.csv.gz) → [magnetict4-w-qr](../results/columns/magnetict4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.76e-12 → 2.76e-12 | +0.24% | +0.24% | -0.75% | 8/8 |
| nestedt4-default | [nestedt4-s-auto](../results/columns/nestedt4-lu.csv.gz) → [nestedt4-w-qr](../results/columns/nestedt4-lu.csv.gz) | 361 → 0 | 0 / 361 | 4.364e-12 → 1.225e-12 | +0.66% | +1.23% | +2.04% | 8/8 |
| nestedt4-fitQR | [nestedt4-s-qr](../results/columns/nestedt4-lu.csv.gz) → [nestedt4-w-qr](../results/columns/nestedt4-lu.csv.gz) | 361 → 0 | 0 / 361 | 4.364e-12 → 1.225e-12 | +1.44% | +2.06% | +1.87% | 8/8 |
| nestedt4-wQR | [nestedt4-w-auto](../results/columns/nestedt4-lu.csv.gz) → [nestedt4-w-qr](../results/columns/nestedt4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.225e-12 → 1.225e-12 | -0.03% | -0.24% | +0.20% | 8/8 |
| tilted60t4-default | [tilted60t4-s-auto](../results/columns/tilted60t4-lu.csv.gz) → [tilted60t4-w-qr](../results/columns/tilted60t4-lu.csv.gz) | 82 → 0 | 0 / 82 | 1.794e-10 → 2.728e-11 | +0.08% | +0.09% | -0.13% | 8/8 |
| tilted60t4-fitQR | [tilted60t4-s-qr](../results/columns/tilted60t4-lu.csv.gz) → [tilted60t4-w-qr](../results/columns/tilted60t4-lu.csv.gz) | 82 → 0 | 0 / 82 | 1.794e-10 → 2.728e-11 | +0.31% | +0.53% | +0.48% | 8/8 |
| tilted60t4-wQR | [tilted60t4-w-auto](../results/columns/tilted60t4-lu.csv.gz) → [tilted60t4-w-qr](../results/columns/tilted60t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.728e-11 → 2.728e-11 | +0.31% | +0.41% | -0.49% | 8/8 |

## 24 · angles

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| orderoffsett4-tQR | [orderoffsett4-t-auto](../results/columns/orderoffsett4-lu.csv.gz) → [orderoffsett4-t-qr](../results/columns/orderoffsett4-lu.csv.gz) | 12 → 0 | 0 / 12 | 1.258e-11 → 2.011e-12 | +0.03% | +0.06% | +0.64% | 8/8 |
| orderoffsett4-wQR | [orderoffsett4-w-auto](../results/columns/orderoffsett4-lu.csv.gz) → [orderoffsett4-w-qr](../results/columns/orderoffsett4-lu.csv.gz) | 30 → 0 | 0 / 30 | 4.461e-11 → 4.461e-11 | +0.55% | +0.61% | +0.11% | 8/8 |
| orderstridet4-tQR | [orderstridet4-t-auto](../results/columns/orderstridet4-lu.csv.gz) → [orderstridet4-t-qr](../results/columns/orderstridet4-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.11e-12 → 2.011e-12 | -0.31% | -0.38% | -0.39% | 8/8 |
| orderstridet4-wQR | [orderstridet4-w-auto](../results/columns/orderstridet4-lu.csv.gz) → [orderstridet4-w-qr](../results/columns/orderstridet4-lu.csv.gz) | 7 → 0 | 0 / 7 | 4.46e-11 → 4.461e-11 | +0.17% | +0.35% | +0.11% | 8/8 |
| w128t4-tQR | [w128t4-t-auto](../results/columns/w128t4-lu.csv.gz) → [w128t4-t-qr](../results/columns/w128t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.663e-12 → 2.013e-12 | +0.14% | +0.12% | -0.67% | 8/8 |
| w128t4-wQR | [w128t4-w-auto](../results/columns/w128t4-lu.csv.gz) → [w128t4-w-qr](../results/columns/w128t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | +0.54% | +0.65% | -0.07% | 8/8 |
| w192t4-tQR | [w192t4-t-auto](../results/columns/w192t4-lu.csv.gz) → [w192t4-t-qr](../results/columns/w192t4-lu.csv.gz) | 175 → 0 | 0 / 175 | 3.633e-11 → 2.012e-12 | -0.13% | -0.18% | +0.61% | 8/8 |
| w192t4-wQR | [w192t4-w-auto](../results/columns/w192t4-lu.csv.gz) → [w192t4-w-qr](../results/columns/w192t4-lu.csv.gz) | 192 → 0 | 0 / 192 | 4.46e-11 → 4.461e-11 | -0.06% | -0.08% | -0.02% | 8/8 |

## 25 · nine

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air9t1-default | [air9t1-s-auto](../results/columns/air9t1-lu.csv.gz) → [air9t1-w-qr](../results/columns/air9t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.105e-12 | -8.77% | -8.89% | +2.37% | 8/8 |
| air9t1-fitQR | [air9t1-s-qr](../results/columns/air9t1-lu.csv.gz) → [air9t1-w-qr](../results/columns/air9t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.105e-12 | +0.94% | +0.97% | +2.36% | 8/8 |
| air9t1-sQR | [air9t1-s-auto](../results/columns/air9t1-lu.csv.gz) → [air9t1-s-qr](../results/columns/air9t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.451e-12 | -7.85% | -7.85% | -0.04% | 8/8 |
| air9t1-wQR | [air9t1-w-auto](../results/columns/air9t1-lu.csv.gz) → [air9t1-w-qr](../results/columns/air9t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.105e-12 → 2.105e-12 | -8.76% | -8.87% | -0.00% | 8/8 |
| air9t4-default | [air9t4-s-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-w-qr](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.105e-12 | -7.91% | -8.06% | +2.34% | 8/8 |
| air9t4-fitQR | [air9t4-s-qr](../results/columns/air9t4-lu.csv.gz) → [air9t4-w-qr](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.105e-12 | -0.60% | -0.65% | +2.33% | 8/8 |
| air9t4-sQR | [air9t4-s-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-s-qr](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.451e-12 | -10.12% | -10.29% | +0.04% | 8/8 |
| air9t4-wQR | [air9t4-w-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-w-qr](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.105e-12 → 2.105e-12 | -5.64% | -5.70% | -0.00% | 8/8 |

## 26 · high

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air10t4-default | [air10t4-s-auto](../results/columns/air10t4-lu.csv.gz) → [air10t4-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.339e-12 → 2.147e-12 | -5.64% | -5.70% | +3.34% | 8/8 |
| air10t4-sQR | [air10t4-s-auto](../results/columns/air10t4-lu.csv.gz) → [air10t4-s-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.339e-12 → 2.34e-12 | -6.57% | -6.76% | +0.03% | 8/8 |
| air10t4-wQR | [air10t4-w-auto](../results/columns/air10t4-lu.csv.gz) → [air10t4-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.147e-12 → 2.147e-12 | -7.77% | -7.86% | -0.03% | 8/8 |
| air8t4-default | [air8t4-s-auto](../results/columns/air8t4-lu.csv.gz) → [air8t4-w-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.49e-12 → 4.223e-12 | -9.57% | -9.76% | +1.89% | 8/8 |
| air8t4-sQR | [air8t4-s-auto](../results/columns/air8t4-lu.csv.gz) → [air8t4-s-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.49e-12 → 2.49e-12 | -7.82% | -7.97% | -0.00% | 8/8 |
| air8t4-wQR | [air8t4-w-auto](../results/columns/air8t4-lu.csv.gz) → [air8t4-w-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.223e-12 → 4.223e-12 | -10.90% | -11.11% | +0.04% | 8/8 |

## 27 · low

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air1t4-default | [air1t4-s-auto](../results/columns/air1t4-lu.csv.gz) → [air1t4-w-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 6.491e-13 | -2.15% | -2.71% | +0.56% | 8/8 |
| air1t4-sQR | [air1t4-s-auto](../results/columns/air1t4-lu.csv.gz) → [air1t4-s-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 1.926e-12 | +0.75% | +0.25% | -0.32% | 8/8 |
| air2t4-default | [air2t4-s-auto](../results/columns/air2t4-lu.csv.gz) → [air2t4-w-qr](../results/columns/air2t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.166e-13 → 3.84e-13 | +3.26% | +3.42% | +1.61% | 8/8 |
| air2t4-sQR | [air2t4-s-auto](../results/columns/air2t4-lu.csv.gz) → [air2t4-s-qr](../results/columns/air2t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.166e-13 → 8.165e-13 | -0.89% | +0.08% | +0.10% | 8/8 |
| air3t4-default | [air3t4-s-auto](../results/columns/air3t4-lu.csv.gz) → [air3t4-w-qr](../results/columns/air3t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 1.027e-12 | +2.34% | +2.72% | +2.33% | 8/8 |
| air3t4-sQR | [air3t4-s-auto](../results/columns/air3t4-lu.csv.gz) → [air3t4-s-qr](../results/columns/air3t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 2.725e-12 | -0.09% | -0.20% | -0.08% | 8/8 |
| air4t4-default | [air4t4-s-auto](../results/columns/air4t4-lu.csv.gz) → [air4t4-w-qr](../results/columns/air4t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.138e-12 → 4.506e-13 | +2.25% | +2.45% | +2.36% | 8/8 |
| air4t4-sQR | [air4t4-s-auto](../results/columns/air4t4-lu.csv.gz) → [air4t4-s-qr](../results/columns/air4t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.138e-12 → 1.68e-12 | -4.88% | -5.52% | -0.00% | 8/8 |
| air5t4-default | [air5t4-s-auto](../results/columns/air5t4-lu.csv.gz) → [air5t4-w-qr](../results/columns/air5t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.839e-12 → 1.585e-12 | -5.08% | -5.51% | -0.90% | 8/8 |
| air5t4-sQR | [air5t4-s-auto](../results/columns/air5t4-lu.csv.gz) → [air5t4-s-qr](../results/columns/air5t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.839e-12 → 3.672e-12 | +0.34% | -0.52% | -0.04% | 8/8 |
| air6t4-default | [air6t4-s-auto](../results/columns/air6t4-lu.csv.gz) → [air6t4-w-qr](../results/columns/air6t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.305e-12 → 1.838e-12 | -0.68% | -0.67% | +18.91% | 8/8 |
| air6t4-sQR | [air6t4-s-auto](../results/columns/air6t4-lu.csv.gz) → [air6t4-s-qr](../results/columns/air6t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.305e-12 → 3.468e-12 | -1.49% | -1.73% | +0.13% | 8/8 |
| air7t4-default | [air7t4-s-auto](../results/columns/air7t4-lu.csv.gz) → [air7t4-w-qr](../results/columns/air7t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.455e-12 → 1.466e-12 | -2.22% | -2.22% | +2.56% | 8/8 |
| air7t4-sQR | [air7t4-s-auto](../results/columns/air7t4-lu.csv.gz) → [air7t4-s-qr](../results/columns/air7t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.455e-12 → 2.042e-12 | +0.54% | +0.45% | +0.08% | 8/8 |

## 28 · switches

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| main1-offDisable | [main1-w-off](../results/columns/main1-lu.csv.gz) → [switch1-w-idleoff](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | -0.16% | -0.06% | -0.07% | 8/8 |
| main1-sDisable | [main1-s-auto](../results/columns/main1-lu.csv.gz) → [switch1-s-idle](../results/columns/switch1-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 3.753e-11 | +0.41% | +0.21% | +0.01% | 8/8 |
| main1-sEnable | [switch1-s-idle](../results/columns/switch1-lu.csv.gz) → [switch1-s-qr](../results/columns/switch1-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 1.801e-11 | +0.04% | +0.03% | -0.20% | 8/8 |
| main1-sNoRHS | [main1-s-off](../results/columns/main1-lu.csv.gz) → [switch1-s-qroff](../results/columns/switch1-lu.csv.gz) | 722 → 722 | 0 / 0 | 1.801e-11 → 1.801e-11 | +0.42% | +0.42% | +0.02% | 8/8 |
| main1-tDisable | [main1-t-auto](../results/columns/main1-lu.csv.gz) → [switch1-t-idle](../results/columns/switch1-lu.csv.gz) | 202 → 202 | 0 / 0 | 3.421e-11 → 3.421e-11 | -0.45% | -0.38% | -0.03% | 8/8 |
| main1-tEnable | [switch1-t-idle](../results/columns/switch1-lu.csv.gz) → [switch1-t-qr](../results/columns/switch1-lu.csv.gz) | 202 → 0 | 0 / 202 | 3.421e-11 → 2.012e-12 | +0.08% | +0.06% | +0.20% | 8/8 |
| main1-tNoRHS | [main1-t-off](../results/columns/main1-lu.csv.gz) → [switch1-t-qroff](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.015e-12 → 2.015e-12 | +0.33% | +0.34% | +0.11% | 8/8 |
| main1-wNoRHS | [main1-w-off](../results/columns/main1-lu.csv.gz) → [switch1-w-qroff](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | -0.35% | -0.30% | -0.02% | 8/8 |
| main4-offDisable | [main4-w-off](../results/columns/main4-lu.csv.gz) → [switch4-w-idleoff](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | -0.42% | -0.09% | +0.09% | 8/8 |
| main4-sDisable | [main4-s-auto](../results/columns/main4-lu.csv.gz) → [switch4-s-idle](../results/columns/switch4-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 3.753e-11 | -0.34% | -0.43% | +0.11% | 8/8 |
| main4-sEnable | [switch4-s-idle](../results/columns/switch4-lu.csv.gz) → [switch4-s-qr](../results/columns/switch4-lu.csv.gz) | 722 → 722 | 0 / 0 | 3.753e-11 → 1.801e-11 | -0.54% | -0.67% | +0.03% | 8/8 |
| main4-sNoRHS | [main4-s-off](../results/columns/main4-lu.csv.gz) → [switch4-s-qroff](../results/columns/switch4-lu.csv.gz) | 722 → 722 | 0 / 0 | 1.801e-11 → 1.801e-11 | +0.35% | +0.32% | +0.03% | 8/8 |
| main4-tDisable | [main4-t-auto](../results/columns/main4-lu.csv.gz) → [switch4-t-idle](../results/columns/switch4-lu.csv.gz) | 202 → 202 | 0 / 0 | 3.421e-11 → 3.421e-11 | -0.54% | -0.53% | -0.13% | 8/8 |
| main4-tEnable | [switch4-t-idle](../results/columns/switch4-lu.csv.gz) → [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 202 → 0 | 0 / 202 | 3.421e-11 → 2.011e-12 | +0.19% | +0.64% | +0.04% | 8/8 |
| main4-tNoRHS | [main4-t-off](../results/columns/main4-lu.csv.gz) → [switch4-t-qroff](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.013e-12 → 2.013e-12 | -0.26% | -0.30% | -2.56% | 8/8 |
| main4-wNoRHS | [main4-w-off](../results/columns/main4-lu.csv.gz) → [switch4-w-qroff](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | +0.19% | +0.26% | +0.08% | 8/8 |

## 29 · nineidle

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air9t4-disabled | [air9t4-w-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-w-idle](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.105e-12 → 2.105e-12 | -1.83% | -1.72% | -0.05% | 8/8 |
| air9t4-sDisable | [air9t4-s-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-s-idle](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.451e-12 | -3.10% | -3.23% | -0.01% | 8/8 |

## 32 · issuecost

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| coatHighP2-cost | [coatHighP2-t-qr](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.212e-11 → 9.533e-11 | -7.90% | -10.30% | -0.83% | 8/8 |
| coatHighP2-default | [coatHighP2-s-auto](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 722 → 0 | 0 / 722 | 8.614e-10 → 9.533e-11 | +1.83% | +2.65% | +0.60% | 8/8 |
| coatHighP2-fitQR | [coatHighP2-s-qr](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 722 → 0 | 0 / 722 | 8.639e-10 → 9.533e-11 | +1.73% | +2.66% | +0.57% | 8/8 |
| coatHighP2-wQR | [coatHighP2-w-auto](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 18 → 0 | 0 / 18 | 1.09e-10 → 9.533e-11 | -0.36% | -0.47% | -0.35% | 8/8 |
| coatHighP2-wRhs | [coatHighP2-w-off](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 0 → 0 | 0 / 0 | 9.535e-11 → 9.533e-11 | -9.90% | -12.73% | -4.66% | 8/8 |
| coatSkewP3-cost | [coatSkewP3-t-qr](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 0 → 103 | 103 / 0 | 2.141e-12 → 6.577e-11 | -13.36% | -15.49% | -1.67% | 8/8 |
| coatSkewP3-default | [coatSkewP3-s-auto](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 722 → 103 | 0 / 619 | 1.763e-11 → 6.577e-11 | +4.58% | +5.30% | +1.19% | 8/8 |
| coatSkewP3-fitQR | [coatSkewP3-s-qr](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 722 → 103 | 0 / 619 | 9.26e-12 → 6.577e-11 | +3.35% | +3.89% | +0.85% | 8/8 |
| coatSkewP3-wQR | [coatSkewP3-w-auto](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 279 → 103 | 0 / 176 | 6.577e-11 → 6.577e-11 | +0.49% | +0.82% | +0.16% | 7/8 |
| coatSkewP3-wRhs | [coatSkewP3-w-off](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 103 → 103 | 0 / 0 | 6.577e-11 → 6.577e-11 | -9.28% | -10.83% | -5.50% | 8/8 |

## 35 · retest

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| coatHighP2-fitQR | [coatHighP2-s-qr](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 722 → 0 | 0 / 722 | 8.639e-10 → 9.533e-11 | +1.61% | +2.23% | +0.86% | 8/8 |
| coatHighP2-wQR | [coatHighP2-w-auto](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 18 → 0 | 0 / 18 | 1.09e-10 → 9.533e-11 | -0.20% | -0.23% | -0.05% | 8/8 |
| coatHighP2-wRhs | [coatHighP2-w-off](../results/columns/coatHighP2-lu.csv.gz) → [coatHighP2-w-qr](../results/columns/coatHighP2-lu.csv.gz) | 0 → 0 | 0 / 0 | 9.535e-11 → 9.533e-11 | -10.11% | -13.04% | -5.00% | 8/8 |
| coatSkewP3-default | [coatSkewP3-s-auto](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 722 → 103 | 0 / 619 | 1.763e-11 → 6.577e-11 | +2.97% | +3.22% | +0.67% | 8/8 |
| coatSkewP3-fitQR | [coatSkewP3-s-qr](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 722 → 103 | 0 / 619 | 9.26e-12 → 6.577e-11 | +3.73% | +4.82% | +0.89% | 8/8 |
| coatSkewP3-wQR | [coatSkewP3-w-auto](../results/columns/coatSkewP3-lu.csv.gz) → [coatSkewP3-w-qr](../results/columns/coatSkewP3-lu.csv.gz) | 279 → 103 | 0 / 176 | 6.577e-11 → 6.577e-11 | +0.44% | +0.39% | -0.03% | 16/16 |
| main1-cost | [switch1-t-qr](../results/columns/switch1-lu.csv.gz) → [switch1-w-qr](../results/columns/switch1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.012e-12 → 4.461e-11 | -37.57% | -39.73% | -4.51% | 8/8 |
| main4-offDisable | [main4-w-off](../results/columns/main4-lu.csv.gz) → [switch4-w-idleoff](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | +0.52% | +0.57% | +0.08% | 8/8 |
| main4-sNoRHS | [main4-s-off](../results/columns/main4-lu.csv.gz) → [switch4-s-qroff](../results/columns/switch4-lu.csv.gz) | 722 → 722 | 0 / 0 | 1.801e-11 → 1.801e-11 | +0.22% | +0.09% | +0.09% | 8/8 |
| main4-tEnable | [switch4-t-idle](../results/columns/switch4-lu.csv.gz) → [switch4-t-qr](../results/columns/switch4-lu.csv.gz) | 202 → 0 | 0 / 202 | 3.421e-11 → 2.011e-12 | +0.00% | -0.07% | -0.42% | 8/8 |
| main4-wNoRHS | [main4-w-off](../results/columns/main4-lu.csv.gz) → [switch4-w-qroff](../results/columns/switch4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.461e-11 → 4.461e-11 | +0.31% | +0.35% | +0.26% | 8/8 |

## 37 · ordercost

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| largeP2-cost | [largeP2-t-qr](../results/columns/largeP2-lu.csv.gz) → [largeP2-w-qr](../results/columns/largeP2-lu.csv.gz) | 0 → 361 | 361 / 0 | 1.508e-12 → 2.196e-11 | -42.60% | -44.13% | -30.38% | 8/8 |
| largeP2-fitQR | [largeP2-s-qr](../results/columns/largeP2-lu.csv.gz) → [largeP2-w-qr](../results/columns/largeP2-lu.csv.gz) | 722 → 361 | 0 / 361 | 4.121e-11 → 2.196e-11 | +8.52% | +9.09% | +1.19% | 8/8 |
| largeP2-tQR | [largeP2-t-auto](../results/columns/largeP2-lu.csv.gz) → [largeP2-t-qr](../results/columns/largeP2-lu.csv.gz) | 290 → 0 | 0 / 290 | 2.152e-11 → 1.508e-12 | -0.94% | -1.00% | +1.06% | 8/8 |
| largeP2-wQR | [largeP2-w-auto](../results/columns/largeP2-lu.csv.gz) → [largeP2-w-qr](../results/columns/largeP2-lu.csv.gz) | 361 → 361 | 0 / 0 | 2.4e-11 → 2.196e-11 | -1.60% | -1.76% | +0.14% | 8/8 |
| largeP3-cost | [largeP3-t-qr](../results/columns/largeP3-lu.csv.gz) → [largeP3-w-qr](../results/columns/largeP3-lu.csv.gz) | 361 → 495 | 134 / 0 | 5.849e-12 → 1.023e-10 | -63.90% | -64.71% | -57.24% | 8/8 |
| largeP3-fitQR | [largeP3-s-qr](../results/columns/largeP3-lu.csv.gz) → [largeP3-w-qr](../results/columns/largeP3-lu.csv.gz) | 722 → 495 | 0 / 227 | 1.246e-10 → 1.023e-10 | +10.06% | +10.49% | +1.44% | 8/8 |
| largeP3-wQR | [largeP3-w-auto](../results/columns/largeP3-lu.csv.gz) → [largeP3-w-qr](../results/columns/largeP3-lu.csv.gz) | 495 → 495 | 0 / 0 | 1.023e-10 → 1.023e-10 | -0.23% | -0.29% | -0.04% | 8/8 |

## 38 · transfercost

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| bodiesLarget4-fitQR | [bodiesLarget4-s-qr](../results/columns/bodiesLarget4-lu.csv.gz) → [bodiesLarget4-w-qr](../results/columns/bodiesLarget4-lu.csv.gz) | 722 → 0 | 0 / 722 | 3.407e-11 → 8.825e-12 | +2.42% | +2.55% | +4.30% | 8/8 |
| bridge60t4-fitQR | [bridge60t4-s-qr](../results/columns/bridge60t4-lu.csv.gz) → [bridge60t4-w-qr](../results/columns/bridge60t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 5.08e-11 → 2.813e-11 | +0.04% | -0.03% | -0.01% | 8/8 |
| bridge60t4-wQR | [bridge60t4-w-auto](../results/columns/bridge60t4-lu.csv.gz) → [bridge60t4-w-qr](../results/columns/bridge60t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.813e-11 → 2.813e-11 | +0.08% | +0.13% | -0.16% | 8/8 |
| sheet40t4-fitQR | [sheet40t4-s-qr](../results/columns/sheet40t4-lu.csv.gz) → [sheet40t4-w-qr](../results/columns/sheet40t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.272e-11 → 6.301e-12 | -1.04% | -1.46% | -1.58% | 8/8 |
| sheet40t4-wQR | [sheet40t4-w-auto](../results/columns/sheet40t4-lu.csv.gz) → [sheet40t4-w-qr](../results/columns/sheet40t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 6.301e-12 → 6.301e-12 | -0.01% | -0.05% | -0.73% | 8/8 |

## 40 · finecost

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| again56t1-cost | [again56t1-t-qr](../results/columns/again56t1-lu.csv.gz) → [again56t1-w-qr](../results/columns/again56t1-lu.csv.gz) | 28 → 48 | 48 / 28 | 1.05e-10 → 1.178e-10 | -5.40% | -7.47% | -0.31% | 8/8 |
| again56t1-wQR | [again56t1-w-auto](../results/columns/again56t1-lu.csv.gz) → [again56t1-w-qr](../results/columns/again56t1-lu.csv.gz) | 46 → 48 | 2 / 0 | 1.391e-10 → 1.178e-10 | -0.42% | -0.47% | +0.12% | 8/8 |
| again56t4-cost | [again56t4-t-qr](../results/columns/again56t4-lu.csv.gz) → [again56t4-w-qr](../results/columns/again56t4-lu.csv.gz) | 28 → 50 | 50 / 28 | 1.05e-10 → 1.177e-10 | -7.03% | -9.20% | -0.39% | 8/8 |
| again56t4-wQR | [again56t4-w-auto](../results/columns/again56t4-lu.csv.gz) → [again56t4-w-qr](../results/columns/again56t4-lu.csv.gz) | 45 → 50 | 5 / 0 | 1.391e-10 → 1.177e-10 | +0.38% | +0.39% | -0.54% | 8/8 |

## 42 · boundarycost

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| limit44t4-default | [limit44t4-s-auto](../results/columns/limit44t4-lu.csv.gz) → [limit44t4-w-qr](../results/columns/limit44t4-lu.csv.gz) | 722 → 33 | 0 / 689 | 3.727e-10 → 1.193e-10 | +1.56% | +2.62% | +0.40% | 8/8 |
| limit50t4-cost | [limit50t4-t-qr](../results/columns/limit50t4-lu.csv.gz) → [limit50t4-w-qr](../results/columns/limit50t4-lu.csv.gz) | 0 → 111 | 111 / 0 | 6.359e-11 → 1.187e-10 | -6.78% | -9.52% | -0.82% | 8/8 |
| limit50t4-default | [limit50t4-s-auto](../results/columns/limit50t4-lu.csv.gz) → [limit50t4-w-qr](../results/columns/limit50t4-lu.csv.gz) | 722 → 111 | 0 / 611 | 3.822e-10 → 1.187e-10 | +0.57% | +0.79% | +0.04% | 8/8 |
| limit50t4-wQR | [limit50t4-w-auto](../results/columns/limit50t4-lu.csv.gz) → [limit50t4-w-qr](../results/columns/limit50t4-lu.csv.gz) | 117 → 111 | 1 / 7 | 1.204e-10 → 1.187e-10 | -0.60% | -0.35% | -0.59% | 8/8 |
| limit51t4-default | [limit51t4-s-auto](../results/columns/limit51t4-lu.csv.gz) → [limit51t4-w-qr](../results/columns/limit51t4-lu.csv.gz) | 722 → 0 | 0 / 722 | 5.54e-10 → 5.728e-11 | +0.27% | +0.25% | +0.61% | 8/8 |
| limit54t4-default | [limit54t4-s-auto](../results/columns/limit54t4-lu.csv.gz) → [limit54t4-w-qr](../results/columns/limit54t4-lu.csv.gz) | 722 → 0 | 0 / 722 | 6.282e-10 → 8.105e-11 | +2.59% | +3.69% | -0.83% | 8/8 |
| limit55t4-cost | [limit55t4-t-qr](../results/columns/limit55t4-lu.csv.gz) → [limit55t4-w-qr](../results/columns/limit55t4-lu.csv.gz) | 46 → 414 | 368 / 0 | 9.731e-11 → 1.62e-10 | -5.04% | -7.02% | +0.04% | 8/8 |
| limit55t4-default | [limit55t4-s-auto](../results/columns/limit55t4-lu.csv.gz) → [limit55t4-w-qr](../results/columns/limit55t4-lu.csv.gz) | 722 → 414 | 0 / 308 | 6.377e-10 → 1.62e-10 | -0.04% | +0.26% | +1.14% | 8/8 |
| limit55t4-wQR | [limit55t4-w-auto](../results/columns/limit55t4-lu.csv.gz) → [limit55t4-w-qr](../results/columns/limit55t4-lu.csv.gz) | 436 → 414 | 4 / 26 | 1.62e-10 → 1.62e-10 | -0.27% | -0.27% | +0.27% | 8/8 |
| limit56t4-default | [limit56t4-s-auto](../results/columns/limit56t4-lu.csv.gz) → [limit56t4-w-qr](../results/columns/limit56t4-lu.csv.gz) | 722 → 50 | 0 / 672 | 8.995e-10 → 1.177e-10 | -1.63% | -2.08% | +0.39% | 8/8 |

## 44 · airtime

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air10t1-default | [air10t1-s-auto](../results/columns/air10t4-lu.csv.gz) → [air10t1-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.339e-12 → 2.147e-12 | -5.40% | -5.46% | +3.19% | 8/8 |
| air10t1-fitQR | [air10t1-s-qr](../results/columns/air10t4-lu.csv.gz) → [air10t1-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.34e-12 → 2.147e-12 | +3.55% | +3.60% | +3.18% | 8/8 |
| air10t1-sQR | [air10t1-s-auto](../results/columns/air10t4-lu.csv.gz) → [air10t1-s-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.339e-12 → 2.34e-12 | -8.47% | -8.55% | +0.00% | 8/8 |
| air10t1-wQR | [air10t1-w-auto](../results/columns/air10t4-lu.csv.gz) → [air10t1-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.147e-12 → 2.147e-12 | -8.59% | -8.50% | +0.00% | 8/8 |
| air1t1-default | [air1t1-s-auto](../results/columns/air1t1-lu.csv.gz) → [air1t1-w-qr](../results/columns/air1t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 6.482e-13 | -1.41% | -1.66% | +1.24% | 8/8 |
| air1t1-fitQR | [air1t1-s-qr](../results/columns/air1t1-lu.csv.gz) → [air1t1-w-qr](../results/columns/air1t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.926e-12 → 6.482e-13 | -1.52% | -2.10% | +0.83% | 8/8 |
| air1t1-sQR | [air1t1-s-auto](../results/columns/air1t1-lu.csv.gz) → [air1t1-s-qr](../results/columns/air1t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 1.926e-12 | -0.30% | -0.40% | -0.17% | 8/8 |
| air1t1-wQR | [air1t1-w-auto](../results/columns/air1t1-lu.csv.gz) → [air1t1-w-qr](../results/columns/air1t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 7.864e-13 → 6.482e-13 | +0.03% | +0.01% | +0.03% | 8/8 |
| air2t1-default | [air2t1-s-auto](../results/columns/air2t1-lu.csv.gz) → [air2t1-w-qr](../results/columns/air2t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.166e-13 → 3.839e-13 | +3.19% | +3.60% | +1.33% | 8/8 |
| air2t1-fitQR | [air2t1-s-qr](../results/columns/air2t1-lu.csv.gz) → [air2t1-w-qr](../results/columns/air2t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.165e-13 → 3.839e-13 | +3.96% | +4.32% | +1.46% | 8/8 |
| air2t1-sQR | [air2t1-s-auto](../results/columns/air2t1-lu.csv.gz) → [air2t1-s-qr](../results/columns/air2t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.166e-13 → 8.165e-13 | -0.56% | -0.53% | -0.05% | 8/8 |
| air2t1-wQR | [air2t1-w-auto](../results/columns/air2t1-lu.csv.gz) → [air2t1-w-qr](../results/columns/air2t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.732e-13 → 3.839e-13 | +0.03% | -0.13% | -0.06% | 8/8 |
| air3t1-default | [air3t1-s-auto](../results/columns/air3t1-lu.csv.gz) → [air3t1-w-qr](../results/columns/air3t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 1.027e-12 | +6.16% | +6.48% | +2.23% | 8/8 |
| air3t1-fitQR | [air3t1-s-qr](../results/columns/air3t1-lu.csv.gz) → [air3t1-w-qr](../results/columns/air3t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 1.027e-12 | +6.31% | +6.64% | +2.26% | 8/8 |
| air3t1-sQR | [air3t1-s-auto](../results/columns/air3t1-lu.csv.gz) → [air3t1-s-qr](../results/columns/air3t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 2.725e-12 | -0.48% | -0.51% | +0.06% | 8/8 |
| air3t1-wQR | [air3t1-w-auto](../results/columns/air3t1-lu.csv.gz) → [air3t1-w-qr](../results/columns/air3t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.027e-12 → 1.027e-12 | -0.25% | -0.30% | -0.01% | 8/8 |
| air4t1-default | [air4t1-s-auto](../results/columns/air4t1-lu.csv.gz) → [air4t1-w-qr](../results/columns/air4t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.138e-12 → 4.507e-13 | +6.10% | +6.40% | +2.10% | 8/8 |
| air4t1-fitQR | [air4t1-s-qr](../results/columns/air4t1-lu.csv.gz) → [air4t1-w-qr](../results/columns/air4t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.68e-12 → 4.507e-13 | +6.42% | +6.67% | +2.10% | 8/8 |
| air4t1-sQR | [air4t1-s-auto](../results/columns/air4t1-lu.csv.gz) → [air4t1-s-qr](../results/columns/air4t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.138e-12 → 1.68e-12 | -0.48% | -0.41% | +0.01% | 8/8 |
| air4t1-wQR | [air4t1-w-auto](../results/columns/air4t1-lu.csv.gz) → [air4t1-w-qr](../results/columns/air4t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.256e-12 → 4.507e-13 | -0.72% | -0.72% | -0.02% | 8/8 |
| air5t1-default | [air5t1-s-auto](../results/columns/air5t1-lu.csv.gz) → [air5t1-w-qr](../results/columns/air5t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.84e-12 → 1.585e-12 | -4.82% | -4.93% | -0.68% | 8/8 |
| air5t1-fitQR | [air5t1-s-qr](../results/columns/air5t1-lu.csv.gz) → [air5t1-w-qr](../results/columns/air5t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.672e-12 → 1.585e-12 | -4.51% | -4.64% | -0.67% | 8/8 |
| air5t1-sQR | [air5t1-s-auto](../results/columns/air5t1-lu.csv.gz) → [air5t1-s-qr](../results/columns/air5t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.84e-12 → 3.672e-12 | -0.34% | -0.37% | +0.04% | 8/8 |
| air5t1-wQR | [air5t1-w-auto](../results/columns/air5t1-lu.csv.gz) → [air5t1-w-qr](../results/columns/air5t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.9e-12 → 1.585e-12 | -0.43% | -0.49% | -0.05% | 8/8 |
| air6t1-default | [air6t1-s-auto](../results/columns/air6t1-lu.csv.gz) → [air6t1-w-qr](../results/columns/air6t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.305e-12 → 1.84e-12 | +3.98% | +4.06% | +19.14% | 8/8 |
| air6t1-fitQR | [air6t1-s-qr](../results/columns/air6t1-lu.csv.gz) → [air6t1-w-qr](../results/columns/air6t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.469e-12 → 1.84e-12 | +4.55% | +4.66% | +19.24% | 8/8 |
| air6t1-sQR | [air6t1-s-auto](../results/columns/air6t1-lu.csv.gz) → [air6t1-s-qr](../results/columns/air6t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.305e-12 → 3.469e-12 | -0.26% | -0.30% | -0.06% | 8/8 |
| air6t1-wQR | [air6t1-w-auto](../results/columns/air6t1-lu.csv.gz) → [air6t1-w-qr](../results/columns/air6t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.218e-12 → 1.84e-12 | -0.45% | -0.45% | -0.04% | 8/8 |
| air7t1-default | [air7t1-s-auto](../results/columns/air7t1-lu.csv.gz) → [air7t1-w-qr](../results/columns/air7t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.455e-12 → 1.466e-12 | +1.72% | +1.74% | +2.50% | 8/8 |
| air7t1-fitQR | [air7t1-s-qr](../results/columns/air7t1-lu.csv.gz) → [air7t1-w-qr](../results/columns/air7t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.041e-12 → 1.466e-12 | +1.84% | +1.86% | +2.59% | 8/8 |
| air7t1-sQR | [air7t1-s-auto](../results/columns/air7t1-lu.csv.gz) → [air7t1-s-qr](../results/columns/air7t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.455e-12 → 2.041e-12 | -0.38% | -0.37% | -0.02% | 8/8 |
| air7t1-wQR | [air7t1-w-auto](../results/columns/air7t1-lu.csv.gz) → [air7t1-w-qr](../results/columns/air7t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.763e-12 → 1.466e-12 | -0.35% | -0.37% | +0.04% | 8/8 |
| air8t1-default | [air8t1-s-auto](../results/columns/air8t1-lu.csv.gz) → [air8t1-w-qr](../results/columns/air8t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.484e-12 → 4.223e-12 | -9.14% | -9.30% | +1.87% | 8/8 |
| air8t1-fitQR | [air8t1-s-qr](../results/columns/air8t1-lu.csv.gz) → [air8t1-w-qr](../results/columns/air8t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.484e-12 → 4.223e-12 | +0.59% | +0.59% | +1.93% | 8/8 |
| air8t1-sQR | [air8t1-s-auto](../results/columns/air8t1-lu.csv.gz) → [air8t1-s-qr](../results/columns/air8t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.484e-12 → 2.484e-12 | -9.55% | -9.67% | -0.00% | 8/8 |
| air8t1-wQR | [air8t1-w-auto](../results/columns/air8t1-lu.csv.gz) → [air8t1-w-qr](../results/columns/air8t1-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.223e-12 → 4.223e-12 | -9.95% | -10.12% | -0.00% | 8/8 |

## 45 · airfits

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air10t4-fitQR | [air10t4-s-qr](../results/columns/air10t4-lu.csv.gz) → [air10t4-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.34e-12 → 2.147e-12 | +2.98% | +2.99% | +3.28% | 8/8 |
| air1t4-fitQR | [air1t4-s-qr](../results/columns/air1t4-lu.csv.gz) → [air1t4-w-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.926e-12 → 6.491e-13 | -1.39% | -1.83% | +0.08% | 8/8 |
| air1t4-wQR | [air1t4-w-auto](../results/columns/air1t4-lu.csv.gz) → [air1t4-w-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 7.836e-13 → 6.491e-13 | -0.19% | -0.21% | -0.17% | 8/8 |
| air2t4-fitQR | [air2t4-s-qr](../results/columns/air2t4-lu.csv.gz) → [air2t4-w-qr](../results/columns/air2t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 8.165e-13 → 3.84e-13 | +3.73% | +4.34% | +1.21% | 8/8 |
| air2t4-wQR | [air2t4-w-auto](../results/columns/air2t4-lu.csv.gz) → [air2t4-w-qr](../results/columns/air2t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.732e-13 → 3.84e-13 | -0.73% | -0.92% | -0.08% | 8/8 |
| air3t4-fitQR | [air3t4-s-qr](../results/columns/air3t4-lu.csv.gz) → [air3t4-w-qr](../results/columns/air3t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 1.027e-12 | +5.10% | +5.52% | +2.38% | 8/8 |
| air3t4-wQR | [air3t4-w-auto](../results/columns/air3t4-lu.csv.gz) → [air3t4-w-qr](../results/columns/air3t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.027e-12 → 1.027e-12 | -0.84% | -0.83% | -0.09% | 8/8 |
| air4t4-fitQR | [air4t4-s-qr](../results/columns/air4t4-lu.csv.gz) → [air4t4-w-qr](../results/columns/air4t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.68e-12 → 4.506e-13 | +3.49% | +3.72% | +2.31% | 8/8 |
| air4t4-wQR | [air4t4-w-auto](../results/columns/air4t4-lu.csv.gz) → [air4t4-w-qr](../results/columns/air4t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.256e-12 → 4.506e-13 | -0.24% | -0.24% | +0.28% | 8/8 |
| air5t4-fitQR | [air5t4-s-qr](../results/columns/air5t4-lu.csv.gz) → [air5t4-w-qr](../results/columns/air5t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.672e-12 → 1.585e-12 | -2.83% | -3.00% | -0.93% | 8/8 |
| air5t4-wQR | [air5t4-w-auto](../results/columns/air5t4-lu.csv.gz) → [air5t4-w-qr](../results/columns/air5t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.901e-12 → 1.585e-12 | -1.02% | -1.05% | +0.10% | 8/8 |
| air6t4-fitQR | [air6t4-s-qr](../results/columns/air6t4-lu.csv.gz) → [air6t4-w-qr](../results/columns/air6t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.468e-12 → 1.838e-12 | +0.19% | +0.20% | +18.98% | 8/8 |
| air6t4-wQR | [air6t4-w-auto](../results/columns/air6t4-lu.csv.gz) → [air6t4-w-qr](../results/columns/air6t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.218e-12 → 1.838e-12 | -0.52% | -0.55% | -0.12% | 8/8 |
| air7t4-fitQR | [air7t4-s-qr](../results/columns/air7t4-lu.csv.gz) → [air7t4-w-qr](../results/columns/air7t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.042e-12 → 1.466e-12 | +0.33% | +0.34% | +2.62% | 8/8 |
| air7t4-wQR | [air7t4-w-auto](../results/columns/air7t4-lu.csv.gz) → [air7t4-w-qr](../results/columns/air7t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 3.763e-12 → 1.466e-12 | -0.15% | -0.16% | +0.04% | 8/8 |
| air8t4-fitQR | [air8t4-s-qr](../results/columns/air8t4-lu.csv.gz) → [air8t4-w-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.49e-12 → 4.223e-12 | +0.52% | +0.52% | +1.87% | 8/8 |

## 46 · reair

| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| air10t4-default | [air10t4-s-auto](../results/columns/air10t4-lu.csv.gz) → [air10t4-w-qr](../results/columns/air10t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.339e-12 → 2.147e-12 | -5.53% | -5.62% | +3.28% | 8/8 |
| air1t4-default | [air1t4-s-auto](../results/columns/air1t4-lu.csv.gz) → [air1t4-w-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 6.491e-13 | -1.53% | -2.14% | +0.33% | 8/8 |
| air1t4-sQR | [air1t4-s-auto](../results/columns/air1t4-lu.csv.gz) → [air1t4-s-qr](../results/columns/air1t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 1.927e-12 → 1.926e-12 | +0.19% | -0.10% | +0.29% | 8/8 |
| air3t4-default | [air3t4-s-auto](../results/columns/air3t4-lu.csv.gz) → [air3t4-w-qr](../results/columns/air3t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.725e-12 → 1.027e-12 | +3.93% | +4.25% | +2.35% | 8/8 |
| air4t4-default | [air4t4-s-auto](../results/columns/air4t4-lu.csv.gz) → [air4t4-w-qr](../results/columns/air4t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.138e-12 → 4.506e-13 | +3.45% | +3.71% | +2.37% | 8/8 |
| air7t4-default | [air7t4-s-auto](../results/columns/air7t4-lu.csv.gz) → [air7t4-w-qr](../results/columns/air7t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 4.455e-12 → 1.466e-12 | +0.50% | +0.53% | +2.60% | 8/8 |
| air8t4-default | [air8t4-s-auto](../results/columns/air8t4-lu.csv.gz) → [air8t4-w-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.49e-12 → 4.223e-12 | -9.23% | -9.44% | +1.75% | 8/8 |
| air8t4-sQR | [air8t4-s-auto](../results/columns/air8t4-lu.csv.gz) → [air8t4-s-qr](../results/columns/air8t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.49e-12 → 2.49e-12 | -9.87% | -10.11% | -0.09% | 8/8 |
| air9t4-sDisable | [air9t4-s-auto](../results/columns/air9t4-lu.csv.gz) → [air9t4-s-idle](../results/columns/air9t4-lu.csv.gz) | 0 → 0 | 0 / 0 | 2.451e-12 → 2.451e-12 | +0.52% | +0.53% | -0.07% | 8/8 |
