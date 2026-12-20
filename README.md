# GHOST 2D · Which equations explain the HH field misses?

**G2D-0015 and G2D-0016 · Linux investigation · 20 December 2026**

**Keep the current solver, accuracy limits and memory protections unchanged.** The inner interface accounts for almost the entire HH discrepancy in three failing fits. Giving those rows more weight still left two failures. Tighter fits recovered accuracy in selected trials at additional computational cost. We have no general speed or memory win to send to desktop timing yet.

[Independent review request](HANDOFF.md) · [Methods](METHODS.md) · [Condition audit](CONDITION.md) · [Reproduce](REPLAY.md) · [Run table](paired.csv) · [Field decomposition](sensitivity.csv) · [Angle coverage](angle_probes.csv)

## Decision evidence

The [previous material review](https://github.com/14cole/20261028_GRIM/blob/964d58d32dea9009ca894e7ce50f49d704061bae/orchestration/completed/MATERIAL-REVIEW.md) reduced the earlier screen from 24 to 21 eligible runs out of 36. Three seeds used the same 800-panel petal mesh. Its full scaled condition exceeded the limit despite passing the estimate. We confirmed this and two nearby cases. A wider estimate deserves independent testing.

The **displaced elliptical core** is a different case. At 1 GHz with 8,832 unknowns its full scaled condition was 883,024, below the limit of one million. HH alone was about 207,020. The following misses remain in scope. All comparisons use the same P1 mesh as their dense LU reference. The control is the prior guarded research fit at the [pinned revisions](REPLAY.md).

| Control fit seed | HH misses / 361 | Peak-normalized error | Worst angle | Signed inner flux share there |
|---|---:|---:|---:|---:|
| 32 | 46 | 1.1684 × 10⁻¹⁰ | 85° | 99.74% |
| 33 | 82 | 1.5758 × 10⁻¹⁰ | 84° | 98.51% |
| 34 | 51 | 1.1806 × 10⁻¹⁰ | 340° | 100.26% |

The 10⁻¹⁰ comparison uses the dense peak of each channel. Claude previously counted 50 misses on seed 34. One value here is only about 1.47 × 10⁻¹³ above the limit. The cause of the one-angle difference is unresolved. Controls 35, 36 and 37 passed. VV passed throughout.

The [transpose solve](METHODS.md) separates the error along each observation direction. The operator term in the inner flux equations nearly equals the observed error at each failing peak. Other terms can cancel, so shares can exceed 100%. Across the three controls, the retained solve contribution peaked below 1.3 × 10⁻¹³ and the dense contribution below 8.8 × 10⁻¹⁴. Across the whole study the reconstructed difference agreed with the measured difference to within 5.42 × 10⁻¹⁴ of peak. This localizes the affected equations. The responsible source columns and approximation steps remain to be identified.

## Can we fix it cheaply?

Each trial below uses the same geometry and fit seed 33. A smaller allowance requests a tighter list approximation. Query counts include both polarizations with shared samples counted once.

| Fit | HH error | Misses | Queries, millions | Max rank | Retained MiB | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Control | 1.58 × 10⁻¹⁰ | 82 | 20.01 | 49 | 412 | 912 |
| Double inner HH flux weights | 1.07 × 10⁻¹⁰ | 17 | 20.67 | 59 | 417 | 926 |
| Half HH allowance | 9.46 × 10⁻¹¹ | 0 | 20.87 | 53 | 417 | 918 |
| Half both allowances | 5.25 × 10⁻¹¹ | 0 | 20.64 | 50 | 419 | 920 |
| Quarter HH allowance | 1.30 × 10⁻¹¹ | 0 | 22.60 | 92 | 427 | 928 |

- Doubling inner flux weights passed four of six seeds. Seeds 33 and 34 still missed 17 and 34 angles. Queries increased 1.8–6.8%.
- Halving only the HH allowance passed 32, 33, 34 and 36 at 4.2–6.4% more queries. Seed 33 had only 5.4% margin. Seed 36 moved from 2.31 × 10⁻¹¹ to 6.72 × 10⁻¹¹.
- On this mesh we tried tightening both channels on seed 33 only. It used fewer queries than tightening HH alone but more than the control. Retained storage rose 1.8%, peak RSS 0.85% and observed CPU time 30.6% over control. Check how the sampling is shared before extrapolating.
- All eight comparisons on two smaller asymmetric meshes at 850 MHz passed, including both controls. The HH-only change raised the split case error from 9.97 × 10⁻¹³ to 2.52 × 10⁻¹².

## Scope and limits

The run table covers 26 compressed runs and five dense reference runs across three meshes, with 18,772 angle-channel comparisons including the repeated endpoint. The three dense runs for the large case had identical field digests. All runs passed the physical and equilibrated full-row screens, with maxima 2.52 × 10⁻¹⁴ and 1.68 × 10⁻¹³. Five compressed runs missed the field target. Trials shared a four-CPU Linux host. Timing observations do not establish a speedup.

Worst magnitude and phase discrepancies were 9.61 × 10⁻⁹ dB and 8.03 × 10⁻⁸ degrees. The smallest reference amplitude was only about 41 dB below peak. No deep-null, continuum accuracy or production threshold claim follows. Four equally spaced HH angles detected the three original failures at 36, 55 and 39 of 90 starting offsets. Twelve detected all three at every tested offset using the known full peak. This retrospective result cannot establish a safe sampling rule.

The next tests should distinguish shared query reuse from rank growth, use unseen seeds and shapes and challenge the wider condition estimate on cases outside the proposed recheck band. Preserve the existing independent review and desktop boundaries.
