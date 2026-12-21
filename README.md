# GHOST 2D · Choosing frequency workers for short sweeps

**G2D-0040 · Cloud research · 21 December 2026 · Linux**

**Keep Automatic.** Forced parallelism is useful in selected cases. The small requests here do not justify globally opening the pool earlier. Investigate larger mixed workloads and dense memory deferrals separately. No solver patch, threshold, forecast or user-facing control changed.

[Reproduction and scope](REPRODUCE.md) · [Paired results](results.csv) · [Family scores](scores.json) · [Selection estimates](opportunity.json) · [Earlier mixed sweep analysis](history.csv)

## Short sweeps

[Main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) on a four-core Linux quota, 5.5 GiB per sweep. One cold interpreter for each of 144 sweeps, each with four frequencies, 361 azimuths and two polarizations. Automatic stayed serial in all 48 requests. Requested two and four refer to concurrent frequencies, with two and one CPUs granted per worker respectively. All comparisons include the costs of failed attempts. Lower times are better.

| Metric | Automatic | Two | Four |
|---|---:|---:|---:|
| Sum of solver times, s | 178.27 | 222.78 | 201.70 |
| Sum with process startup and export, s | 224.27 | 267.36 | 245.76 |
| Median first result, s | 1.36 | 2.97 | 2.81 |
| Median last callback gap, s | 0.70 | 0.15 | 0.04 |
| Median peak tree RSS, MiB | 139.71 | 330.51 | 506.83 |
| Median peak tree PSS, MiB | 133.18 | 261.38 | 371.08 |
| Parent replays | 0 | 48 | 0 |
| Backend retries | 0 | 0 | 36 |
| Median solver change | — | +16.5% | +17.1% |
| Median cold change | — | +11.4% | +10.9% |
| Median RSS change | — | +137.2% | +257.0% |
| Median PSS change | — | +98.9% | +174.8% |
| Faster families / 8 | — | 1 | 2 |
| Faster shapes / 16 | — | 3 | 6 |
| Faster pairs / 48 | — | 11 | 16 |
| Excluding the airfoil | — | +16.5% | +23.2% |
| Second shape in each family only | — | +6.9% | +1.3% |
| Omitting each family in turn | — | +14.5% to +18.6% | +13.4% to +20.8% |

Absolute times are medians per arm. Percentage changes are medians of paired relative changes in the same round, aggregated first by shape and then by family. Consequently the ratio of two printed times may differ from the paired change. Three fresh rounds per case. Small differences can change sign at this sample size. The comparison measures dispatch choices including observed fallback costs. Fixed widths remain unqualified.

### By shape

| Geometry | Family | Unknowns | Auto s | Two s | Four s | Two vs Auto | Four vs Auto | Deferred at 2 / 4 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| notch | pec | 382–388 | 3.57 | 3.67 | 3.61 | -1.5% | -0.8% | 0 / 0 |
| shield | impedance | 366–367 | 2.98 | 3.70 | 3.57 | +24.3% | +18.6% | 0 / 0 |
| ramp | sheet | 306–308 | 2.63 | 3.01 | 3.31 | +14.3% | +25.5% | 0 / 0 |
| prism | dielectric | 418–420 | 2.49 | 3.06 | 3.38 | +21.9% | +31.3% | 0 / 0 |
| backed | coating | 372–374 | 2.63 | 5.66 | 3.50 | +104.5% | +32.0% | 12 / 0 |
| offset | nested | 406–406 | 2.79 | 5.10 | 4.39 | +82.7% | +57.3% | 12 / 0 |
| gap | multiple | 424–424 | 3.36 | 6.24 | 5.31 | +85.7% | +57.8% | 12 / 0 |
| bridge | sheet_body | 528–548 | 4.73 | 4.38 | 4.14 | -7.3% | -12.4% | 0 / 0 |
| fin | pec | 565–567 | 3.85 | 4.16 | 3.97 | +5.1% | -0.2% | 0 / 0 |
| lip | impedance | 421–424 | 3.99 | 3.89 | 3.76 | +4.7% | -3.9% | 0 / 0 |
| strips | sheet | 400–400 | 2.98 | 3.31 | 3.56 | +8.2% | +16.0% | 0 / 0 |
| magnet | dielectric | 522–526 | 2.96 | 3.37 | 3.44 | +15.2% | +20.1% | 0 / 0 |
| foil | coating | 578–674 | 8.30 | 10.36 | 7.90 | +26.6% | -5.3% | 0 / 0 |
| insert | nested | 534–536 | 3.30 | 5.85 | 5.37 | +70.1% | +62.8% | 12 / 0 |
| islands | multiple | 584–584 | 3.76 | 3.76 | 3.86 | +5.5% | +2.8% | 0 / 0 |
| loose | sheet_body | 607–613 | 4.51 | 4.10 | 4.21 | -8.9% | -3.9% | 0 / 0 |

### Diagnosis

The last result can follow the penultimate result closely under parallelism, while the first result takes substantially longer to arrive. Worker startup, planning, simultaneous assembly, thread budgets and recovery all affect the elapsed time. They cannot be separated just by subtracting the callback gap. See the timing, reservation and worker records in [initial](all.gz) and [additional](extra.gz) data. Each file contains gzipped JSON Lines in measurement order.

Two-worker dense residual-copy checks refused a local allocation on backed, offset, gap and insert. The parent recovered these frequencies after the pool drained. Four-worker cases on offset, gap and insert switched to the tiled backend after a failed attempt. Both events matter when timing the scheduler. With RAM-backed scratch and a small allowance per worker, results can differ from ordinary disk scratch on Windows. Preserve resource safeguards. Compare the [previous reservation study](https://github.com/14cole/20261028_GRIM/blob/576236d6f0c206fcdebd210b172e09cffc92dcc7/orchestration/evidence/records/cloud/G2D-0025-v001-grants.md).

## How much could a different cutoff buy?

The planning scores span 0.55 to 4.72. All are below the current automatic pool threshold of 8. The following is **retrospective**. It operates on the recorded 16 median times per arm and scores one request per shape. It cannot predict larger requests. A positive percentage is slower.

| Choice | Total solver s | vs serial | Median RSS change | Worst time change |
|---|---:|---:|---:|---:|
| Fastest observed width per shape, with hindsight | 57.20 | -2.8% | +0.0% | +0.0% |
| Least observed RSS per shape | 58.84 | +0.0% | +0.0% | +0.0% |
| Best recorded cutoff, 2 workers | 58.73 | -0.2% | +0.0% | +0.0% |
| Cutoff learned on other seven families, 2 workers | 58.84 | +0.0% | +0.0% | +0.0% |
| Best recorded cutoff, 4 workers | 58.31 | -0.9% | +0.0% | +2.9% |
| Cutoff learned on other seven families, 4 workers | 58.71 | -0.2% | +0.0% | +2.9% |

Even hindsight saved just 2.8% of the time summed over 16 requests. It changed four decisions and increased peak tree RSS by up to 247% on an individual shape. The median RSS change is zero because the other 12 stayed serial. The observed cutoff result includes the option of leaving the pool off. The held-out numbers measure transfer to held-out families under the same conditions. The held-out savings are within timing variability. Keep the existing cutoff.

## Numerical checks

All 415,872 timed complex outputs were present. The maximum channel-peak difference from the first Automatic sweep was 2.36e-12. The maximum condition estimate was 2.703e+04. Every run passed the production quality gate. The delivered frequency counts were 540 dense and 36 tiled.

A separate direct-RHS dense solve at each of 64 geometry-frequency points provided the reference. All 127,072 replay columns passed every-row residual checks. Largest physical error 2.59e-14, equilibrated 2e-14, channel-peak field error 2.34e-12. Maximum magnitude and phase differences were 2.81e-10 dB and 1.79e-09 degrees. No sample below −80 dB, so no deep-null conclusion.

The [initial replay](audits.gz) matched CPU grants but used the full budget for a separate solve. This reproduced dense delivery. It missed the three four-worker tiled paths. [Backend-aware replays](checktile.gz) on those inputs reproduced all corresponding field hashes. Every timed field array matched a checked plan byte for byte, including the additional rounds. Numerical claims concern the discretized problem. These controls share assembly code with the solver. No independent continuum calculation here.

## Larger mixed workloads

Separate analysis of [G2D-0022](https://github.com/14cole/20261028_GRIM/tree/876793169bad078cf49594c46871fb395aac7e2d), using the published worker events. Times below are seconds from **single prior runs**. These stay separate from the small sweeps. That research candidate combined a width decision and extra dense headroom. The data cannot isolate the effect of either change.

| Workload | Solver time, main → candidate | Time with just one worker active | Final callback gap | Gate |
|---|---:|---:|---:|---|
| Airfoil 1–10 GHz | 563.6 → 484.9 | 31.9 → 1.9 | 31.8 → 1.8 | Passed |
| Impedance | 64.3 → 48.2 | 56.6 → 40.1 | 56.6 → 40.1 | Passed |
| Magnetic | 74.3 → 67.6 | 2.8 → 1.2 | 2.8 → 1.2 | Passed |
| Unequal lossy pair | 180.8 → 92.1 | 164.1 → 0.7 | 87.2 → 0.6 | Both fail at 39 and 40 GHz. Excluded. |

A long tail matters most in the impedance control. On the magnet the first result was delayed from 4.5 to 57.0 s even though total time improved. On the airfoil the two-worker control on unmodified main took 497.5 s. Large mixed problems warrant separate experiments, including confirmation on ordinary Windows scratch. The short tests here exercise dense and tiled delivery. The earlier study includes actual hierarchical execution. There is no new large hierarchical speed claim.

**Decision.** Retain the shipping policy. Prioritize assembly and factorization profiling through the dense-to-hierarchical transition across multiple material families. Treat the Windows grant trace as independent evidence. Neither the airfoil nor any one shape can justify a default change.
