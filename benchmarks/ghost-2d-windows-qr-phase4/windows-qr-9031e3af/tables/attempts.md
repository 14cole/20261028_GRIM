# Airfoil reconstruction diagnostics

[Report](../README.md) · [Delivered solutions](airfoil.md) · [All native checks](../results/attempts/checks.csv.gz) · [Discarded columns](../results/attempts/discarded.csv.gz) · [Decision differences](../results/attempts/decisions.csv)

Instrumented four-thread replays use fresh validation samples. Their final solution, retained residual and field digests must match the original captures. All real checks, retries and suspensions are left in place. A checked column can pass individually and still be discarded with the rest of a rejected batch. No discarded field is delivered.

## Checked and discarded batches

P and E use a second independent dense audit of the entire trial. Dense only counts columns over P or E that passed the native check. Native only counts the reverse. The trial gate uses its own physical, scaled and sampled measurements. A mismatch need not change the complete-batch decision.

| Run | Pol | Width | Native misses | P | E | Dense only | Native only | Trial P max | Trial E max | Trial L₂ max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air8t4-s-auto | HH | 256 | 5 | 0 | 0 | 0 | 5 | 6.8e-14 | 7.47e-14 | 2.56e-09 |
| air8t4-w-auto | HH | 256 | 5 | 0 | 0 | 0 | 5 | 4.02e-14 | 4.89e-14 | 2.56e-09 |
| air9t4-s-auto | HH | 256 | 25 | 0 | 0 | 0 | 25 | 7.01e-14 | 7.21e-14 | 5.08e-09 |
| air9t4-w-auto | HH | 256 | 25 | 0 | 0 | 0 | 25 | 2.79e-14 | 4.46e-14 | 5.08e-09 |
| air10t4-s-auto | HH | 256 | 17 | 0 | 0 | 0 | 17 | 3.59e-14 | 8.34e-14 | 4.2e-09 |
| air10t4-w-auto | HH | 256 | 17 | 0 | 0 | 0 | 17 | 1.48e-13 | 4.15e-14 | 4.21e-09 |

## HH checks before any recovery

Columns after the peak angle show the largest physical bound, dimensionless check, sampled check, inactive-row representation term, transported basis term and closure anywhere in the batch. The maxima can occur at different angles. The physical bound is the live product quantity. The table above contains independent P and E for the discarded blocks. A suspended direct batch has no trial row. [Peaks including VV and simultaneous terms](../results/attempts/peaks.csv)

| Run | Start | Retained + new | Failed | Check | At | Physical | Scaled | Sample | Inactive | Transport | Closure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air1t4-s-auto | 0 | 0 + 34 | 0 | 3.76e-14 | 1° | 1.8e-15 | 3.76e-14 | 6.04e-15 | 3.76e-14 | 2.1e-17 | 4.42e-17 |
| air1t4-s-auto | 256 | 34 + 7 | 0 | 4.37e-14 | 315° | 2.09e-15 | 4.37e-14 | 6.41e-15 | 4.37e-14 | 3.46e-17 | 5.6e-17 |
| air1t4-s-qr | 0 | 0 + 34 | 0 | 4.33e-15 | 255° | 4.35e-17 | 4.35e-17 | 4.33e-15 | 0 | 1.9e-17 | 4.8e-17 |
| air1t4-s-qr | 256 | 34 + 7 | 0 | 5.02e-15 | 276° | 5.43e-17 | 5.43e-17 | 5.02e-15 | 0 | 2.45e-17 | 5.82e-17 |
| air1t4-w-auto | 0 | 0 + 34 | 0 | 3.76e-14 | 1° | 1.8e-15 | 3.76e-14 | 1.06e-14 | 3.76e-14 | 2.26e-17 | 4.28e-17 |
| air1t4-w-auto | 256 | 34 + 7 | 0 | 4.37e-14 | 315° | 2.09e-15 | 4.37e-14 | 1.2e-14 | 4.37e-14 | 4.06e-17 | 5.22e-17 |
| air1t4-w-qr | 0 | 0 + 34 | 0 | 3.66e-15 | 43° | 5.03e-17 | 5.03e-17 | 3.66e-15 | 0 | 2.49e-17 | 4.86e-17 |
| air1t4-w-qr | 256 | 34 + 7 | 0 | 4.11e-15 | 318° | 5.54e-17 | 5.54e-17 | 4.11e-15 | 0 | 3.52e-17 | 5.58e-17 |
| air2t4-s-auto | 0 | 0 + 41 | 0 | 6.88e-14 | 109° | 1.64e-15 | 6.88e-14 | 2.96e-15 | 6.88e-14 | 2.52e-16 | 4.12e-17 |
| air2t4-s-auto | 256 | 41 + 10 | 0 | 1.55e-13 | 324° | 3.71e-15 | 1.55e-13 | 2.33e-15 | 1.55e-13 | 5.45e-17 | 6.85e-17 |
| air2t4-s-qr | 0 | 0 + 41 | 0 | 5.01e-15 | 59° | 3.37e-17 | 2.52e-16 | 5.01e-15 | 0 | 2.52e-16 | 3.47e-17 |
| air2t4-s-qr | 256 | 41 + 10 | 0 | 5.12e-15 | 319° | 5.78e-17 | 5.78e-17 | 5.12e-15 | 0 | 4.93e-17 | 5.51e-17 |
| air2t4-w-auto | 0 | 0 + 41 | 0 | 6.88e-14 | 109° | 1.64e-15 | 6.88e-14 | 1.88e-15 | 6.88e-14 | 2.52e-16 | 3.49e-17 |
| air2t4-w-auto | 256 | 41 + 10 | 0 | 1.55e-13 | 324° | 3.71e-15 | 1.55e-13 | 1.48e-15 | 1.55e-13 | 5.44e-17 | 6.45e-17 |
| air2t4-w-qr | 0 | 0 + 41 | 0 | 3.58e-15 | 41° | 3.28e-17 | 2.52e-16 | 3.58e-15 | 0 | 2.52e-16 | 3.18e-17 |
| air2t4-w-qr | 256 | 41 + 10 | 0 | 2.66e-15 | 293° | 6.48e-17 | 6.48e-17 | 2.66e-15 | 0 | 4.93e-17 | 5.38e-17 |
| air3t4-s-auto | 0 | 0 + 47 | 0 | 1.05e-13 | 228° | 1.67e-15 | 1.05e-13 | 3.78e-15 | 1.05e-13 | 1.35e-15 | 3.76e-17 |
| air3t4-s-auto | 256 | 47 + 13 | 0 | 7e-14 | 325° | 1.11e-15 | 7e-14 | 4.37e-15 | 7e-14 | 9.16e-16 | 5.52e-17 |
| air3t4-s-qr | 0 | 0 + 47 | 0 | 5.26e-15 | 48° | 3.58e-17 | 1.35e-15 | 5.26e-15 | 0 | 1.35e-15 | 3.76e-17 |
| air3t4-s-qr | 256 | 47 + 13 | 0 | 4.29e-15 | 360° | 7.02e-17 | 9.16e-16 | 4.29e-15 | 0 | 9.16e-16 | 5.51e-17 |
| air3t4-w-auto | 0 | 0 + 47 | 0 | 1.05e-13 | 228° | 1.67e-15 | 1.05e-13 | 3.6e-15 | 1.05e-13 | 1.35e-15 | 4.47e-17 |
| air3t4-w-auto | 256 | 47 + 13 | 0 | 7e-14 | 325° | 1.11e-15 | 7e-14 | 4.92e-15 | 7e-14 | 9.16e-16 | 6.93e-17 |
| air3t4-w-qr | 0 | 0 + 47 | 0 | 4.53e-15 | 49° | 4.13e-17 | 1.35e-15 | 4.53e-15 | 0 | 1.35e-15 | 4.32e-17 |
| air3t4-w-qr | 256 | 47 + 13 | 0 | 5.14e-15 | 290° | 5.61e-17 | 9.16e-16 | 5.14e-15 | 0 | 9.16e-16 | 5.89e-17 |
| air4t4-s-auto | 0 | 0 + 53 | 0 | 2.51e-13 | 12° | 2.99e-15 | 2.51e-13 | 1.68e-14 | 2.51e-13 | 3.38e-15 | 3.64e-17 |
| air4t4-s-auto | 256 | 53 + 15 | 0 | 3.19e-13 | 354° | 3.8e-15 | 3.19e-13 | 4.15e-15 | 3.19e-13 | 5.07e-15 | 4.68e-17 |
| air4t4-s-qr | 0 | 0 + 53 | 0 | 3.38e-15 | 39° | 4.06e-17 | 3.38e-15 | 3.28e-15 | 0 | 3.38e-15 | 4.18e-17 |
| air4t4-s-qr | 256 | 53 + 15 | 0 | 5.07e-15 | 310° | 6.04e-17 | 5.07e-15 | 3.87e-15 | 0 | 5.07e-15 | 4.31e-17 |
| air4t4-w-auto | 0 | 0 + 53 | 0 | 2.51e-13 | 12° | 2.99e-15 | 2.51e-13 | 1.19e-15 | 2.51e-13 | 3.38e-15 | 3.72e-17 |
| air4t4-w-auto | 256 | 53 + 15 | 0 | 3.19e-13 | 354° | 3.8e-15 | 3.19e-13 | 1.39e-15 | 3.19e-13 | 5.07e-15 | 3.82e-17 |
| air4t4-w-qr | 0 | 0 + 53 | 0 | 3.38e-15 | 39° | 4.03e-17 | 3.38e-15 | 1.73e-15 | 0 | 3.38e-15 | 4.06e-17 |
| air4t4-w-qr | 256 | 53 + 15 | 0 | 5.07e-15 | 310° | 6.04e-17 | 5.07e-15 | 1.77e-15 | 0 | 5.07e-15 | 4.91e-17 |
| air5t4-s-auto | 0 | 0 + 59 | 0 | 5.59e-13 | 59° | 5.33e-15 | 5.59e-13 | 1.07e-13 | 5.59e-13 | 3.26e-15 | 4.54e-17 |
| air5t4-s-auto | 256 | 59 + 17 | 0 | 9.38e-14 | 331° | 8.95e-16 | 9.38e-14 | 6.26e-14 | 9.38e-14 | 5.61e-15 | 1.3e-16 |
| air5t4-s-qr | 0 | 0 + 59 | 0 | 1.3e-14 | 27° | 4.75e-17 | 3.26e-15 | 1.3e-14 | 0 | 3.26e-15 | 4.58e-17 |
| air5t4-s-qr | 256 | 59 + 17 | 0 | 1.05e-14 | 360° | 5.3e-17 | 5.55e-15 | 1.05e-14 | 0 | 5.55e-15 | 5.56e-17 |
| air5t4-w-auto | 0 | 0 + 59 | 0 | 5.59e-13 | 59° | 5.33e-15 | 5.59e-13 | 7.2e-15 | 5.59e-13 | 3.26e-15 | 4.8e-17 |
| air5t4-w-auto | 256 | 59 + 17 | 0 | 9.38e-14 | 331° | 8.95e-16 | 9.38e-14 | 6.49e-15 | 9.38e-14 | 5.61e-15 | 1.38e-16 |
| air5t4-w-qr | 0 | 0 + 59 | 0 | 4.37e-15 | 44° | 4.99e-17 | 3.26e-15 | 4.37e-15 | 0 | 3.26e-15 | 4e-17 |
| air5t4-w-qr | 256 | 59 + 17 | 0 | 5.55e-15 | 315° | 5.3e-17 | 5.55e-15 | 3.18e-15 | 0 | 5.55e-15 | 4.89e-17 |
| air6t4-s-auto | 0 | 0 + 64 | 0 | 5.44e-13 | 249° | 4.33e-15 | 5.44e-13 | 1.37e-14 | 5.44e-13 | 3.52e-15 | 4.05e-17 |
| air6t4-s-auto | 256 | 64 + 19 | 0 | 2.11e-13 | 360° | 2.6e-15 | 2.11e-13 | 1.35e-14 | 2.11e-13 | 5.99e-15 | 3.17e-15 |
| air6t4-s-qr | 0 | 0 + 64 | 0 | 5.02e-14 | 41° | 7.52e-17 | 3.52e-15 | 5.02e-14 | 0 | 3.52e-15 | 3.93e-17 |
| air6t4-s-qr | 256 | 64 + 19 | 0 | 3.69e-14 | 360° | 5.7e-17 | 6.1e-15 | 3.69e-14 | 0 | 6.1e-15 | 5.84e-17 |
| air6t4-w-auto | 0 | 0 + 64 | 0 | 5.44e-13 | 249° | 4.33e-15 | 5.44e-13 | 2.9e-13 | 5.44e-13 | 3.52e-15 | 4.26e-17 |
| air6t4-w-auto | 256 | 64 + 19 | 0 | 2.11e-13 | 360° | 2.65e-15 | 2.11e-13 | 1.14e-13 | 2.11e-13 | 5.99e-15 | 3.06e-15 |
| air6t4-w-qr | 0 | 0 + 64 | 0 | 4.1e-15 | 233° | 7.56e-17 | 3.52e-15 | 4.1e-15 | 0 | 3.52e-15 | 4.2e-17 |
| air6t4-w-qr | 256 | 64 + 19 | 0 | 6.1e-15 | 285° | 6.31e-17 | 6.1e-15 | 5.74e-15 | 0 | 6.1e-15 | 6.11e-17 |
| air7t4-s-auto | 0 | 0 + 69 | 0 | 6.75e-13 | 42° | 4.6e-15 | 6.75e-13 | 1.38e-14 | 6.75e-13 | 1.91e-17 | 4.25e-17 |
| air7t4-s-auto | 256 | 69 + 21 | 0 | 1.98e-13 | 304° | 1.98e-13 | 1.98e-13 | 2.77e-14 | 1.06e-13 | 2.25e-13 | 1.23e-13 |
| air7t4-s-qr | 0 | 0 + 69 | 0 | 9.04e-15 | 35° | 6.84e-17 | 6.84e-17 | 9.04e-15 | 0 | 1.91e-17 | 3.96e-17 |
| air7t4-s-qr | 256 | 69 + 21 | 0 | 1.1e-14 | 304° | 7.48e-17 | 1.1e-14 | 6.61e-15 | 0 | 1.1e-14 | 4.68e-17 |
| air7t4-w-auto | 0 | 0 + 69 | 0 | 6.75e-13 | 42° | 4.6e-15 | 6.75e-13 | 7.16e-15 | 6.75e-13 | 2.05e-17 | 3.58e-17 |
| air7t4-w-auto | 256 | 69 + 21 | 0 | 3.53e-13 | 308° | 3.53e-13 | 3.53e-13 | 1.36e-14 | 1.06e-13 | 3.78e-13 | 1.72e-13 |
| air7t4-w-qr | 0 | 0 + 69 | 0 | 4.29e-15 | 90° | 6.2e-17 | 6.2e-17 | 4.29e-15 | 0 | 2.96e-17 | 4.02e-17 |
| air7t4-w-qr | 256 | 69 + 21 | 0 | 1.1e-14 | 304° | 7.48e-17 | 1.1e-14 | 5.71e-15 | 0 | 1.1e-14 | 3.82e-17 |
| air8t4-s-auto | 0 | 0 + 73 | 5 | 1.19e-12 | 243° | 7.11e-15 | 1.19e-12 | 1.02e-14 | 1.19e-12 | 1.99e-17 | 4.06e-17 |
| air8t4-s-qr | 0 | 0 + 73 | 0 | 1.6e-14 | 0° | 7.85e-17 | 8.4e-17 | 1.6e-14 | 0 | 1.99e-17 | 3.63e-17 |
| air8t4-s-qr | 256 | 73 + 22 | 0 | 2.66e-14 | 303° | 1.59e-16 | 2.66e-14 | 2.11e-14 | 0 | 2.66e-14 | 7.61e-17 |
| air8t4-w-auto | 0 | 0 + 73 | 5 | 1.19e-12 | 243° | 7.11e-15 | 1.19e-12 | 1.28e-14 | 1.19e-12 | 2e-17 | 4.19e-17 |
| air8t4-w-qr | 0 | 0 + 73 | 0 | 2.49e-14 | 35° | 8.57e-17 | 8.57e-17 | 2.49e-14 | 0 | 2.56e-17 | 4.65e-17 |
| air8t4-w-qr | 256 | 73 + 22 | 0 | 2.63e-14 | 303° | 1.57e-16 | 2.63e-14 | 1.48e-14 | 0 | 2.63e-14 | 7.51e-17 |
| air9t4-s-auto | 0 | 0 + 77 | 25 | 1.87e-12 | 9° | 9.93e-15 | 1.87e-12 | 1.87e-12 | 1.87e-12 | 1.79e-17 | 3.64e-17 |
| air9t4-s-qr | 0 | 0 + 78 | 0 | 2.02e-14 | 88° | 5.36e-17 | 1e-16 | 2.02e-14 | 0 | 1.79e-17 | 4.9e-17 |
| air9t4-s-qr | 256 | 78 + 24 | 0 | 9.54e-15 | 323° | 4.43e-16 | 8.16e-15 | 9.54e-15 | 0 | 8.16e-15 | 3.67e-16 |
| air9t4-w-auto | 0 | 0 + 77 | 25 | 1.87e-12 | 9° | 9.93e-15 | 1.87e-12 | 1.69e-14 | 1.87e-12 | 1.81e-17 | 3.53e-17 |
| air9t4-w-qr | 0 | 0 + 78 | 0 | 1.38e-14 | 24° | 5.28e-17 | 9.99e-17 | 1.38e-14 | 0 | 2.08e-17 | 3.94e-17 |
| air9t4-w-qr | 256 | 78 + 24 | 0 | 1.31e-14 | 325° | 2.87e-16 | 8.16e-15 | 1.31e-14 | 0 | 8.16e-15 | 3.14e-16 |
| air10t4-s-auto | 0 | 0 + 83 | 17 | 1.91e-12 | 23° | 9.13e-15 | 1.91e-12 | 1.79e-14 | 1.91e-12 | 3.51e-15 | 4.86e-17 |
| air10t4-s-qr | 0 | 0 + 84 | 0 | 2.71e-14 | 39° | 1.05e-16 | 3.51e-15 | 2.71e-14 | 0 | 3.51e-15 | 4.56e-17 |
| air10t4-s-qr | 256 | 84 + 26 | 0 | 2.44e-14 | 323° | 1.37e-16 | 1.09e-14 | 2.44e-14 | 0 | 1.09e-14 | 1.16e-16 |
| air10t4-w-auto | 0 | 0 + 83 | 17 | 1.91e-12 | 23° | 9.13e-15 | 1.91e-12 | 1.37e-14 | 1.91e-12 | 3.51e-15 | 4.25e-17 |
| air10t4-w-qr | 0 | 0 + 84 | 0 | 1.24e-14 | 31° | 1.02e-16 | 3.51e-15 | 1.24e-14 | 0 | 3.51e-15 | 3.54e-17 |
| air10t4-w-qr | 256 | 84 + 26 | 0 | 1.09e-14 | 315° | 1.05e-16 | 1.09e-14 | 9.9e-15 | 0 | 1.09e-14 | 1.29e-16 |

## At the largest delivered HH coefficient error

The relative L₂ error uses the independent dense coefficient vector at that angle. For an accepted trial, its representation, transport and closure use retained-system scaling. A direct result produced after rejection or suspension has no such trial decomposition. [Both polarizations](../results/attempts/worst_coefficients.csv)

| Run | Angle | Delivered | Relative L₂ | Representation | Inactive | Transport | Closure | Largest weight |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| air1t4-s-auto | 253° | accepted | 8.76e-10 | 3.55e-14 | 3.55e-14 | 1.39e-17 | 1.88e-17 | 42.4 |
| air1t4-s-qr | 4° | accepted | 6.49e-11 | 1.19e-17 | 0 | 1.64e-17 | 2.03e-17 | 27.3 |
| air1t4-w-auto | 253° | accepted | 8.74e-10 | 3.55e-14 | 3.55e-14 | 1.23e-17 | 2.3e-17 | 42.4 |
| air1t4-w-qr | 180° | accepted | 2.12e-12 | 1.59e-18 | 0 | 8.49e-18 | 1.43e-17 | 23.4 |
| air2t4-s-auto | 324° | accepted | 8.14e-10 | 1.55e-13 | 1.55e-13 | 4.36e-17 | 2.79e-17 | 24.5 |
| air2t4-s-qr | 174° | accepted | 3.63e-11 | 3.03e-18 | 0 | 6.21e-17 | 1.28e-17 | 36.3 |
| air2t4-w-auto | 324° | accepted | 8.13e-10 | 1.55e-13 | 1.55e-13 | 4.36e-17 | 2.48e-17 | 24.5 |
| air2t4-w-qr | 96° | accepted | 2.87e-12 | 7e-18 | 0 | 2.03e-16 | 1.71e-17 | 56 |
| air3t4-s-auto | 168° | accepted | 6.21e-10 | 5.06e-14 | 5.06e-14 | 6.93e-16 | 1.96e-17 | 40.5 |
| air3t4-s-qr | 202° | accepted | 4.32e-11 | 2.92e-18 | 0 | 6.28e-16 | 2.18e-17 | 52.7 |
| air3t4-w-auto | 168° | accepted | 6.19e-10 | 5.06e-14 | 5.06e-14 | 6.93e-16 | 2.01e-17 | 40.5 |
| air3t4-w-qr | 177° | accepted | 1.23e-11 | 4.48e-18 | 0 | 6.97e-16 | 2.64e-17 | 33.3 |
| air4t4-s-auto | 84° | accepted | 1.4e-09 | 1.61e-13 | 1.61e-13 | 1.78e-15 | 1.78e-17 | 62.1 |
| air4t4-s-qr | 95° | accepted | 7.66e-11 | 8.99e-18 | 0 | 3.28e-15 | 1.46e-17 | 68.8 |
| air4t4-w-auto | 84° | accepted | 1.4e-09 | 1.61e-13 | 1.61e-13 | 1.78e-15 | 2.03e-17 | 62.1 |
| air4t4-w-qr | 213° | accepted | 2.65e-11 | 6.32e-18 | 0 | 2.02e-15 | 1.42e-17 | 47.6 |
| air5t4-s-auto | 178° | accepted | 1.14e-09 | 1.95e-13 | 1.95e-13 | 2.22e-15 | 4.54e-17 | 58.7 |
| air5t4-s-qr | 176° | accepted | 8.33e-11 | 1.17e-17 | 0 | 2.22e-15 | 2.65e-17 | 60.3 |
| air5t4-w-auto | 178° | accepted | 1.14e-09 | 1.95e-13 | 1.95e-13 | 2.22e-15 | 3.12e-17 | 58.7 |
| air5t4-w-qr | 179° | accepted | 4.03e-11 | 1.07e-17 | 0 | 2.22e-15 | 2.49e-17 | 57.9 |
| air6t4-s-auto | 179° | accepted | 2.57e-09 | 3.62e-13 | 3.62e-13 | 2.22e-15 | 1.75e-17 | 55.9 |
| air6t4-s-qr | 6° | accepted | 8.36e-11 | 6.53e-17 | 0 | 6.53e-16 | 3.93e-17 | 65.7 |
| air6t4-w-auto | 179° | accepted | 2.58e-09 | 3.62e-13 | 3.62e-13 | 2.22e-15 | 1.89e-17 | 55.9 |
| air6t4-w-qr | 177° | accepted | 4.28e-11 | 1.61e-17 | 0 | 2.21e-15 | 1.88e-17 | 58.2 |
| air7t4-s-auto | 85° | accepted | 4.33e-09 | 6.47e-13 | 6.47e-13 | 6.69e-18 | 1.97e-17 | 88.6 |
| air7t4-s-qr | 179° | accepted | 5.75e-11 | 3.01e-17 | 0 | 1.05e-17 | 2.21e-17 | 45.4 |
| air7t4-w-auto | 85° | accepted | 4.33e-09 | 6.47e-13 | 6.47e-13 | 7.67e-18 | 2.15e-17 | 88.6 |
| air7t4-w-qr | 304° | accepted | 4.04e-11 | 1.1e-18 | 0 | 1.1e-14 | 2.16e-17 | 45.8 |
| air8t4-s-auto | 355° | suspended | 5.6e-11 | — | — | — | — | — |
| air8t4-s-qr | 300° | accepted | 6.27e-11 | 1.74e-17 | 0 | 2.5e-14 | 5.87e-17 | 64 |
| air8t4-w-auto | 355° | suspended | 2.75e-11 | — | — | — | — | — |
| air8t4-w-qr | 300° | accepted | 4.8e-11 | 1.74e-17 | 0 | 2.5e-14 | 7.51e-17 | 64 |
| air9t4-s-auto | 10° | retry | 1.46e-10 | — | — | — | — | — |
| air9t4-s-qr | 10° | accepted | 1.46e-10 | 3.07e-17 | 0 | 1.22e-17 | 2.05e-17 | 90.8 |
| air9t4-w-auto | 36° | retry | 1.01e-11 | — | — | — | — | — |
| air9t4-w-qr | 311° | accepted | 4.96e-11 | 9.15e-18 | 0 | 7.96e-15 | 2.69e-16 | 61.5 |
| air10t4-s-auto | 182° | retry | 6.71e-11 | — | — | — | — | — |
| air10t4-s-qr | 315° | accepted | 7.22e-11 | 9.33e-18 | 0 | 1.09e-14 | 7.85e-17 | 49.3 |
| air10t4-w-auto | 324° | suspended | 1.82e-11 | — | — | — | — | — |
| air10t4-w-qr | 314° | accepted | 5.28e-11 | 1.22e-17 | 0 | 1.07e-14 | 1.06e-16 | 56.9 |
