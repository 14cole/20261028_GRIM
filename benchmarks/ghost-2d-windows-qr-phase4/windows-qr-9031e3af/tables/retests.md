# Independent checks of unusual timing groups

[Timing discussion](../PERFORMANCE.md) · [All changes](../results/review/retests.csv) · [Flagged processes](deviations.md) · [Fresh pairs](../results/pairs.csv)

The initial campaign highlighted 19 comparisons. The 8 GHz combined change was also repeated because one pair ran slower despite a shorter angular stage. The complete groups were rerun in new processes with new native validation samples. All initial and follow-up observations remain separate. The first and second entries in a cell report the initial and repeat campaigns respectively.

The time and memory columns show median paired percentage changes from control to candidate. Negative means less time or memory. Flags count individual processes. A recurring flag is the same diagnostic criterion in both campaigns for that group. It may involve a different arm or a different cause. A field change counts a complex output digest that differs from the matched numerical capture.

| Group | Pairs | Solver | Process | CPU | Assembly | Angular | Peak working set | Flags | Recurring criteria | Field changes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| air10t4-default | 4 → 4 | -5.70% → -5.62% | -5.64% → -5.53% | -5.46% → -5.92% | +2.64% → +2.29% | -38.06% → -39.99% | +3.34% → +3.28% | 1 → 0 | — | 0 → 0 |
| air1t4-default | 4 → 4 | -2.71% → -2.14% | -2.15% → -1.53% | -5.46% → -2.45% | -4.44% → -4.08% | -0.54% → -0.31% | +0.56% → +0.33% | 2 → 0 | — | 0 → 0 |
| air1t4-sQR | 4 → 4 | +0.25% → -0.10% | +0.75% → +0.19% | +4.47% → +1.14% | +1.08% → -0.17% | -1.95% → -0.72% | -0.32% → +0.29% | 1 → 0 | — | 0 → 0 |
| air3t4-default | 4 → 4 | +2.72% → +4.25% | +2.34% → +3.93% | +7.29% → +4.05% | +7.65% → +7.37% | -8.58% → -4.68% | +2.33% → +2.35% | 2 → 0 | — | 0 → 0 |
| air4t4-default | 4 → 4 | +2.45% → +3.71% | +2.25% → +3.45% | +5.22% → +4.86% | +4.86% → +6.36% | -6.09% → -4.61% | +2.36% → +2.37% | 1 → 0 | — | 0 → 0 |
| air7t4-default | 4 → 4 | -2.22% → +0.53% | -2.22% → +0.50% | -2.07% → +0.72% | -1.56% → +0.28% | -6.63% → -1.97% | +2.56% → +2.60% | 2 → 0 | — | 0 → 0 |
| air8t4-default | 4 → 4 | -9.76% → -9.44% | -9.57% → -9.23% | -9.33% → -8.24% | -1.23% → +0.26% | -45.18% → -45.13% | +1.89% → +1.75% | 0 → 0 | — | 0 → 0 |
| air8t4-sQR | 4 → 4 | -7.97% → -10.11% | -7.82% → -9.87% | -6.70% → -9.26% | +0.33% → -0.43% | -44.46% → -45.41% | -0.00% → -0.09% | 1 → 0 | — | 0 → 0 |
| air9t4-sDisable | 4 → 4 | -3.23% → +0.53% | -3.10% → +0.52% | -1.63% → +0.79% | -2.60% → +0.54% | -4.03% → +0.19% | -0.01% → -0.07% | 1 → 0 | — | 0 → 0 |
| coatHighP2-fitQR | 4 → 4 | +2.66% → +2.23% | +1.73% → +1.61% | +7.66% → +4.06% | +4.32% → +3.74% | +1.11% → +0.78% | +0.57% → +0.86% | 1 → 0 | — | 0 → 0 |
| coatHighP2-wQR | 4 → 4 | -0.47% → -0.23% | -0.36% → -0.20% | +0.00% → -1.40% | -0.85% → -0.21% | +0.52% → -0.44% | -0.35% → -0.05% | 1 → 0 | — | 0 → 0 |
| coatHighP2-wRhs | 4 → 4 | -12.73% → -13.04% | -9.90% → -10.11% | -8.78% → -8.26% | +0.66% → -0.91% | -56.47% → -55.92% | -4.66% → -5.00% | 1 → 0 | — | 0 → 0 |
| coatSkewP3-default | 4 → 4 | +5.30% → +3.22% | +4.58% → +2.97% | +4.79% → +3.58% | +8.03% → +5.55% | +1.21% → -0.40% | +1.19% → +0.67% | 1 → 0 | — | 0 → 0 |
| coatSkewP3-fitQR | 4 → 4 | +3.89% → +4.82% | +3.35% → +3.73% | +0.83% → +2.74% | +5.74% → +7.38% | -0.07% → +0.88% | +0.85% → +0.89% | 2 → 0 | — | 0 → 0 |
| coatSkewP3-wQR | 4 → 8 | +0.82% → +0.39% | +0.49% → +0.44% | +0.13% → +0.05% | +1.25% → +0.18% | -3.02% → +1.17% | +0.16% → -0.03% | 2 → 0 | — | 1 → 0 |
| main1-cost | 8 → 4 | -39.77% → -39.73% | -37.63% → -37.57% | -38.05% → -38.07% | -47.86% → -48.00% | -4.40% → -3.84% | -4.44% → -4.51% | 1 → 0 | — | 0 → 0 |
| main4-offDisable | 4 → 4 | -0.09% → +0.57% | -0.42% → +0.52% | -1.59% → +1.00% | -2.20% → +1.01% | +0.72% → +0.35% | +0.09% → +0.08% | 1 → 0 | — | 0 → 0 |
| main4-sNoRHS | 4 → 4 | +0.32% → +0.09% | +0.35% → +0.22% | +1.88% → -0.15% | +0.72% → -0.08% | +1.84% → -0.27% | +0.03% → +0.09% | 2 → 0 | — | 0 → 0 |
| main4-tEnable | 4 → 4 | +0.64% → -0.07% | +0.19% → +0.00% | -0.37% → +1.18% | +0.07% → +0.10% | -1.76% → -2.63% | +0.04% → -0.42% | 2 → 0 | — | 0 → 0 |
| main4-wNoRHS | 4 → 4 | +0.26% → +0.35% | +0.19% → +0.31% | +1.78% → +0.29% | +0.16% → +0.53% | +1.66% → -0.02% | +0.08% → +0.26% | 1 → 0 | — | 0 → 0 |
