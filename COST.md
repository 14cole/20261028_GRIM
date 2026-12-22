# Fresh-process cost and scale

## Design

I selected the two original high-contrast failures, a magnetic body, an asymmetric nested body, a sheet plus dielectric body and a P2 transfer before timing. The six cases give 18 matched pairs at one thread and 18 at four. Each pair has adjacent frozen and candidate children. The order flips between repetitions and is counterbalanced by case and thread budget. Each arm starts with a new process and a fixed validation seed sequence. No dense audits, Python monitoring hooks, diagnostic matrix copies or solution block writes run inside the small timing trials. The separate desktop supervisor remained active on every process.

The solver timer spans the solve and execution context. Process wall includes imports, setup and exit. CPU comes from Windows process times. For each case take the median of three paired percentage changes. The first column for each budget below is the median of those six case estimates. The other column compares sums of the six individual arm medians. These estimators answer different questions. Negative means lower cost. The sample is too small and too targeted to infer a general speedup or establish a memory bound.

| Quantity | 1T equal cases | 1T sum | 4T equal cases | 4T sum |
|---|---|---|---|---|
| Solver wall | +3.07% | +3.29% | +2.06% | +2.34% |
| Process wall | +2.22% | +2.49% | +1.22% | +1.39% |
| Process CPU | +2.43% | +2.50% | +1.36% | +2.05% |
| H-matrix assembly | +4.03% | +3.96% | +3.99% | +4.65% |
| Factorization | +1.39% | +1.12% | -0.08% | -0.36% |
| RHS stage | +4.51% | +6.90% | +0.82% | +1.74% |
| Peak working set | +0.58% | +0.93% | +1.12% | +1.03% |
| Peak private commit | +0.58% | +0.82% | +0.34% | +1.17% |
| Retained operator | +1.57% | +1.66% | +1.57% | +1.66% |
| Coefficients | +0.33% | +0.98% | +0.33% | +0.98% |

## Results by case

Old and new times are separate within-arm medians in seconds. Δ is the median paired change. Wins count faster candidate solver times. WS is process working set and H is retained operator storage for both channels. [Individual pairs](results/pairs.csv) · [All medians and ranges](results/case-medians.csv) · [Raw times and resource peaks](results/runs.csv)

| T | Case | Old s | New s | Solver Δ | Wins | CPU Δ | Commit Δ | WS Δ | H Δ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | extreme | 5.751 | 5.998 | +4.80% | 1/3 | +2.70% | +0.93% | +0.93% | +2.34% |
| 1 | magnet | 2.798 | 2.770 | -1.01% | 2/3 | -1.56% | +1.33% | +1.35% | +0.00% |
| 1 | insert | 3.164 | 3.241 | +2.89% | 0/3 | +2.15% | +0.20% | +0.22% | +0.95% |
| 1 | cyl768 | 5.370 | 5.568 | +3.24% | 0/3 | +3.10% | +1.66% | +1.86% | +2.19% |
| 1 | loose | 3.797 | 3.795 | -0.54% | 2/3 | -0.93% | -0.22% | -0.31% | +0.00% |
| 1 | xfer_p2 | 6.335 | 6.739 | +6.82% | 0/3 | +6.28% | +0.22% | +0.24% | +2.26% |
| 4 | extreme | 4.720 | 4.887 | +3.78% | 0/3 | +1.17% | +0.21% | +0.90% | +2.34% |
| 4 | magnet | 2.374 | 2.369 | -0.22% | 2/3 | -2.12% | +0.36% | +1.78% | +0.00% |
| 4 | insert | 2.726 | 2.776 | +1.65% | 0/3 | -1.67% | +5.16% | +1.34% | +0.95% |
| 4 | cyl768 | 4.402 | 4.521 | +2.46% | 0/3 | +3.86% | +4.70% | +1.33% | +2.19% |
| 4 | loose | 3.229 | 3.254 | +0.50% | 0/3 | +1.55% | -4.41% | +0.26% | +0.00% |
| 4 | xfer_p2 | 4.724 | 4.887 | +3.72% | 0/3 | +3.23% | +0.31% | +0.79% | +2.26% |

The largest one-thread increase was the P2 transfer. The four-thread increases were largest on `extreme` and the P2 transfer. Small improvements on other controls were of the same order as run variability. Peak commitment and working set do not move in lockstep. The signed changes and absolute peaks both matter for capacity planning.

| T | Case | Old WS MiB | New WS MiB | Old commit MiB | New commit MiB | Best pair | Worst pair |
|---|---|---|---|---|---|---|---|
| 1 | extreme | 372.80 | 377.15 | 413.16 | 417.00 | -3.14% | +5.29% |
| 1 | magnet | 227.78 | 230.45 | 265.77 | 268.48 | -2.27% | +1.76% |
| 1 | insert | 243.07 | 244.16 | 280.86 | 282.19 | +1.83% | +3.50% |
| 1 | cyl768 | 356.39 | 363.56 | 395.25 | 402.59 | +3.07% | +5.06% |
| 1 | loose | 199.87 | 200.05 | 237.77 | 238.02 | -1.26% | +0.67% |
| 1 | xfer_p2 | 394.93 | 396.16 | 433.07 | 434.18 | +5.04% | +8.58% |
| 4 | extreme | 382.30 | 385.75 | 801.60 | 806.09 | +2.24% | +5.03% |
| 4 | magnet | 235.48 | 239.66 | 658.18 | 660.55 | -2.03% | +0.55% |
| 4 | insert | 252.85 | 256.25 | 641.04 | 674.79 | +0.30% | +1.82% |
| 4 | cyl768 | 373.16 | 377.61 | 762.39 | 797.88 | +2.24% | +3.77% |
| 4 | loose | 208.60 | 209.04 | 627.82 | 600.12 | +0.30% | +1.11% |
| 4 | xfer_p2 | 409.48 | 412.71 | 830.63 | 832.61 | +2.00% | +4.10% |

## Where the time went

Assembly uses the H-matrix timer, which is present for all six cases. The outer compressed assembly timer is absent on the single-dielectric route. The table gives median new minus frozen seconds for each stage, plus the change in normalized coefficient requests and operator bytes. The RHS stage includes work timed as linear solve. Times can overlap and must not be summed. Stage measurements indicate where changes occurred. They do not isolate the individual causal contributions of the fit, correction or memory edits.

| T | Case | Assembly | Factor | RHS | Solve | Far field | Coefficients | H MiB Δ |
|---|---|---|---|---|---|---|---|---|
| 1 | extreme | +0.134 | +0.014 | +0.080 | +0.050 | 0.000 | +0.70% | +3.35 |
| 1 | magnet | -0.013 | +0.008 | +0.003 | +0.002 | 0.000 | +0.00% | +0.00 |
| 1 | insert | +0.062 | 0.000 | +0.015 | 0.000 | +0.000 | +0.15% | +0.76 |
| 1 | cyl768 | +0.145 | +0.007 | +0.041 | 0.000 | 0.000 | +0.51% | +3.10 |
| 1 | loose | -0.003 | +0.002 | -0.011 | -0.003 | 0.000 | +0.00% | +0.00 |
| 1 | xfer_p2 | +0.277 | +0.015 | +0.086 | +0.025 | +0.001 | +2.99% | +3.59 |
| 4 | extreme | +0.107 | 0.000 | +0.037 | +0.035 | -0.001 | +0.69% | +3.35 |
| 4 | magnet | -0.011 | +0.001 | -0.002 | -0.002 | 0.000 | +0.00% | +0.00 |
| 4 | insert | +0.040 | -0.002 | +0.010 | -0.001 | 0.000 | +0.15% | +0.76 |
| 4 | cyl768 | +0.133 | -0.001 | +0.013 | -0.006 | 0.000 | +0.50% | +3.10 |
| 4 | loose | +0.007 | +0.003 | -0.002 | -0.001 | 0.000 | +0.00% | +0.00 |
| 4 | xfer_p2 | +0.184 | -0.003 | -0.006 | -0.005 | -0.001 | +2.99% | +3.59 |

All 76 clean processes matched the corresponding audit on scene, dimensions, seed sequence, backend, factor columns, complete field digest, retained operator bytes, maximum rank and coefficient count. The time driver returns a smaller metadata set. For inverse bytes, detailed angular compression, sampled errors, construction checks and query counts use the linked instrumented observations. [Checks](results/timing-identity.csv) · [Per-factor records](results/factors.csv) · [Raw stage times](results/stages.csv)

Among the repeated timings the longest unchanged sampled CPU interval was 0.102 s and the longest gap between consecutive samples was 0.103 s. The [variation review](results/timing-variation.csv) flagged no timed process. All measurements were kept. Sampling is insufficient to attribute brief stalls to scheduling or I/O. No profiling, thermal controls or system-wide changes were applied during clean timings.

On `xfer_p2`, median assembly time increased by 0.277 s at one thread and 0.184 s at four, with 2.99% more shared coefficient requests. On `cyl768` the corresponding assembly increases were 0.145 and 0.133 s. Across all six cases the median assembly change was +4.03% and +3.99% respectively. At four threads the median factorization change was effectively flat (−0.08%). This points to assembly as a useful target for further measurement.

## Automatic selection at scale

Both large meshes were run with a 5 GiB request, one thread and fresh automatic selection. Each had a single timing pair and a separate instrumented pair with matched field hashes. Both builds used the hierarchical CPU backend. P/Q/F counts come from fresh dense references. The other columns give the clean measurements, except inverse storage from the matching diagnostic process. H and inverse values are sums across both polarizations.

| Case | Arm | P/Q/F | Peak q | Field | Solver s | CPU s | Commit MiB | WS MiB | H MiB | Inverse MiB |
|---|---|---|---|---|---|---|---|---|---|---|
| wideinsert_16_2.5 | old | 0/0/0 | 7.4e-13 | 1.38e-11 | 27.766 | 28.875 | 1,442.80 | 1,402.34 | 751.22 | 313.59 |
| wideinsert_16_2.5 | new | 0/0/0 | 3.85e-15 | 1.26e-11 | 30.859 | 32.000 | 1,471.55 | 1,430.77 | 786.06 | 313.59 |
| wideember_8.2_2 | old | 0/0/0 | 8.83e-14 | 1.08e-12 | 23.353 | 24.484 | 1,125.36 | 1,085.62 | 506.65 | 268.82 |
| wideember_8.2_2 | new | 0/0/0 | 8.83e-14 | 1.08e-12 | 23.521 | 24.609 | 1,124.47 | 1,085.03 | 506.65 | 268.82 |

| Case | N | First | Solver Δ | Commit Δ | WS Δ | H Δ | Coefficients Δ |
|---|---|---|---|---|---|---|---|
| wideinsert_16_2.5 | 12654 | new | +11.14% | +1.99% | +2.03% | +4.64% | +0.38% |
| wideember_8.2_2 | 13120 | old | +0.72% | -0.08% | -0.05% | +0.00% | +0.00% |

[Large accuracy rows](results/cases.csv) · [Per-angle files](results/angles) · [Layouts and tile admission](results/layouts.csv)

| Case | Arm | H rank | Inverse rank | Queries | Coefficients | Factor cols | Corrected | RHS fallbacks |
|---|---|---|---|---|---|---|---|---|
| wideinsert_16_2.5 | new | 79 | 98 | 184 | 18443570 | 100 | 0 | 0 |
| wideinsert_16_2.5 | old | 69 | 98 | 184 | 18373104 | 100 | 0 | 0 |
| wideember_8.2_2 | old | 59 | 73 | 190 | 10726562 | 108 | 0 | 0 |
| wideember_8.2_2 | new | 59 | 73 | 190 | 10726562 | 108 | 0 | 0 |

Separate reference admission was checked again for each polarization with at least 7 GiB of both physical and commit headroom for a 6 GiB request. The 4-thread dense children ran in series and held only their own reference polarization. These observed reference times include matrix serialization and evaluation against both candidate solutions. They are excluded from all performance comparisons.

| Case | Pol. | N | Observed s | Commit MiB | WS MiB | Min free RAM MiB | Min free commit MiB |
|---|---|---|---|---|---|---|---|
| wideinsert_16_2.5 | VV | 12654 | 35.034 | 5,562.11 | 5,305.67 | 11377 | 8913 |
| wideinsert_16_2.5 | HH | 12654 | 34.097 | 5,586.34 | 5,300.70 | 11539 | 8916 |
| wideember_8.2_2 | VV | 13120 | 46.964 | 3,330.39 | 3,024.48 | 12470 | 11130 |
| wideember_8.2_2 | HH | 13120 | 46.481 | 3,333.31 | 3,027.49 | 12577 | 11110 |

The `wideember` VV reference originally requested in-memory residuals. The solver refused a 6.02 GiB forecast against the stable 6.00 GiB reservation with 15.89 GiB available. The request yielded no solution. I kept the refusal, verified disk backing and free space, and requested the built-in disk residual policy for both `wideember` polarizations at 6 GiB each. Each retained all original rows in a 2,754,150,400-byte spool. The copy digest agreed with the independently replayed original matrix for each polarization. The `wideinsert` references used in-memory residuals. [Refusal](results/refusal.json) · [Dense storage](results/reference-storage.csv)

In the single `wideinsert` pair, compressed assembly rose from 13.75 to 15.48 s, factorization from 3.50 to 3.73 s, and the RHS stage from 4.68 to 5.30 s. The corresponding inverse size remained 313.59 MiB. Treat these as observations on one desktop, without significance claims.

The reference solves are deliberate offline checks with a different budget from the automatic arms. They do not establish that either same-mesh dense problem would be admitted at 5 GiB, or that both polarizations could be kept resident together. Neither a small measured peak nor a lower RSS observation on another system justifies reducing the forecast.
