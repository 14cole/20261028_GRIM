# Does the cost of QR change with fit?

[Report](../README.md) · [Direct comparisons](../results/run_order.csv) · [All ten measures](../results/cost_interaction.csv) · [Sensitivity to order](stability.md)

A negative percentage means the second setting costs less. Each of the five measured effects comes from separate, alternating pairs. The airfoil measurements cover one process per arm with ten calls at 1–10 GHz. The four-thread repeat replaces only the fit comparison at fixed support QR in the calculation. The other four measured effects are shared with the original row. The ordinary fit comparison for that budget is from the follow-up block.

The QR comparison holds fit fixed. The fit comparison changes standard to weighted while holding QR fixed. The combined comparison goes directly from standard ordinary to weighted support. All use the median B/A ratio. The first interaction divides the weighted QR ratio by the standard QR ratio. The second divides the fit ratio on support QR by that on ordinary QR. Both would equal one, shown as 0%, if the changes were exactly multiplicative and the timings noiseless. Disagreement between estimates shows how much the result depends on which observations are used. These descriptive cross-checks have no statistical coverage guarantee.

## Solver time

| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| coatLarge | 1 | -0.24% | -0.33% | +3.80% | +4.11% | +3.85% | -0.09% | +0.30% |
| coatLarge | 4 | +0.02% | -0.08% | +4.42% | +4.36% | +4.44% | -0.09% | -0.06% |
| airfoil | 1 | -5.32% | -5.37% | +2.03% | +2.18% | -3.51% | -0.05% | +0.15% |
| airfoil | 4 | -5.13% | -5.63% | +0.88% | +0.27% | -4.35% | -0.53% | -0.61% |
| airfoil repeat | 4 | -5.13% | -5.63% | +0.88% | +0.82% | -4.35% | -0.53% | -0.05% |

## Process wall

| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| coatLarge | 1 | -0.19% | -0.35% | +3.31% | +3.75% | +3.53% | -0.16% | +0.43% |
| coatLarge | 4 | +0.06% | -0.08% | +3.81% | +3.85% | +3.91% | -0.14% | +0.04% |
| airfoil | 1 | -5.31% | -5.36% | +2.02% | +2.17% | -3.50% | -0.05% | +0.15% |
| airfoil | 4 | -5.10% | -5.62% | +0.88% | +0.27% | -4.33% | -0.55% | -0.60% |
| airfoil repeat | 4 | -5.10% | -5.62% | +0.88% | +0.81% | -4.33% | -0.55% | -0.06% |

## Process CPU

| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| coatLarge | 1 | -0.44% | +0.43% | +4.14% | +3.75% | +3.60% | +0.87% | -0.37% |
| coatLarge | 4 | -0.68% | -0.12% | +6.11% | +3.01% | +6.02% | +0.57% | -2.92% |
| airfoil | 1 | -5.34% | -5.34% | +1.98% | +2.11% | -3.55% | -0.00% | +0.13% |
| airfoil | 4 | -4.65% | -4.77% | +0.78% | +1.66% | -3.93% | -0.12% | +0.88% |
| airfoil repeat | 4 | -4.65% | -4.77% | +0.78% | +0.89% | -3.93% | -0.12% | +0.11% |

## Working set

| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| coatLarge | 1 | +0.16% | +0.08% | +0.84% | +0.74% | +0.65% | -0.08% | -0.11% |
| coatLarge | 4 | -0.10% | +0.09% | +0.70% | +0.82% | +0.55% | +0.18% | +0.12% |
| airfoil | 1 | -0.02% | -0.01% | +3.19% | +3.15% | +3.20% | +0.01% | -0.03% |
| airfoil | 4 | +0.03% | -0.09% | +3.19% | +3.19% | +3.23% | -0.12% | -0.00% |
| airfoil repeat | 4 | +0.03% | -0.09% | +3.19% | +3.17% | +3.23% | -0.12% | -0.02% |

## Peak commit

| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| coatLarge | 1 | +0.14% | +0.10% | +0.74% | +0.68% | +0.57% | -0.05% | -0.05% |
| coatLarge | 4 | +0.31% | +0.12% | +0.37% | +0.33% | +0.45% | -0.19% | -0.04% |
| airfoil | 1 | -0.03% | -0.01% | +3.00% | +2.96% | +2.99% | +0.02% | -0.03% |
| airfoil | 4 | +0.05% | -0.08% | +2.65% | +2.65% | +2.68% | -0.12% | +0.00% |
| airfoil repeat | 4 | +0.05% | -0.08% | +2.65% | +2.66% | +2.68% | -0.12% | +0.01% |

## Which process finished sooner?

Only solver time is shown below. In AB the candidate ran second. In BA the control ran second. The last column is the median change from first to second, independent of setting. A second-place win records a shorter duration for the arm launched second. There are no exclusions.

| Target | Threads | Change | Phase | Overall | AB | BA | Second faster | Second vs first |
|---|---:|---|---|---:|---:|---:|---:|---:|
| coatLarge | 1 | s-auto → s-qr | 20-principal | -0.24% | +0.09% | -0.59% | 2 / 8 | +0.34% |
| coatLarge | 1 | w-auto → w-qr | 20-principal | -0.33% | -0.47% | -0.33% | 4 / 8 | +0.03% |
| coatLarge | 1 | s-auto → w-auto | 20-principal | +3.80% | +3.73% | +3.91% | 2 / 4 | -0.01% |
| coatLarge | 1 | s-qr → w-qr | 20-principal | +4.11% | +3.81% | +4.25% | 4 / 8 | -0.25% |
| coatLarge | 1 | s-auto → w-qr | 20-principal | +3.85% | +4.06% | +3.73% | 4 / 8 | +0.29% |
| coatLarge | 4 | s-auto → s-qr | 20-principal | +0.02% | -0.06% | +0.07% | 5 / 8 | -0.07% |
| coatLarge | 4 | w-auto → w-qr | 20-principal | -0.08% | +0.12% | -0.47% | 2 / 8 | +0.20% |
| coatLarge | 4 | s-auto → w-auto | 20-principal | +4.42% | +4.50% | +4.16% | 2 / 4 | +0.33% |
| coatLarge | 4 | s-qr → w-qr | 20-principal | +4.36% | +4.16% | +4.64% | 4 / 8 | -0.02% |
| coatLarge | 4 | s-auto → w-qr | 20-principal | +4.44% | +4.33% | +4.48% | 4 / 8 | +0.07% |
| airfoil | 1 | s-auto → s-qr | one | -5.32% | -5.50% | -4.98% | 2 / 4 | -0.23% |
| airfoil | 1 | w-auto → w-qr | one | -5.37% | -5.38% | -5.37% | 2 / 4 | +0.18% |
| airfoil | 1 | s-auto → w-auto | one | +2.03% | +1.93% | +2.04% | 2 / 4 | -0.07% |
| airfoil | 1 | s-qr → w-qr | one | +2.18% | +2.07% | +2.26% | 2 / 4 | -0.08% |
| airfoil | 1 | s-auto → w-qr | one | -3.51% | -3.51% | -3.51% | 2 / 4 | +0.01% |
| airfoil | 4 | s-auto → s-qr | whole | -5.13% | -6.44% | -5.13% | 2 / 4 | +0.60% |
| airfoil | 4 | w-auto → w-qr | whole | -5.63% | -5.91% | -5.12% | 2 / 4 | -0.38% |
| airfoil | 4 | s-auto → w-auto | follow | +0.88% | +0.88% | +0.77% | 1 / 4 | +0.43% |
| airfoil | 4 | s-qr → w-qr | whole | +0.27% | -2.16% | +4.14% | 4 / 4 | -2.41% |
| airfoil | 4 | s-auto → w-qr | whole | -4.35% | -4.35% | -4.31% | 2 / 4 | +0.02% |
| airfoil | 4 | s-qr → w-qr | follow | +0.82% | +0.25% | +0.82% | 3 / 4 | -0.73% |
