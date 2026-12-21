# G2D-0025 · Reservations for dense copies and frequency worker count

Cloud research · 21 December 2026 · [Per-sweep records](G2D-0025-v001-grants.csv) · [Prior trials and harness](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5)

**Recommendation.** Keep a bounded spare reservation as a candidate for the native Windows screen. Leave the shipping scheduler alone. A smaller worker pool can be both faster and cheaper under a tight budget. Neither a fixed worker count nor an unconditional grant increase is justified.

## Experiment

Use [main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) directly. Linux x86-64, Xeon Platinum 8573C, four CPUs, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. The scratch filesystem is RAM-backed. It cannot be used to discount the cost of a dense residual copy. This makes copy admission a stress case. Native Windows with ordinary disk scratch may behave very differently.

In the [pinned grant study](https://github.com/14cole/20261028_GRIM/blob/28d992dca921b9c410da1d1e752b0ca97413f6f5/tables/capacity.csv), all 21 frequency-level copy shortfalls in two magnetic and two pair runs at 6 GiB were below 40 MiB. That motivated a 64 MiB **cap** in this trial. More work can fit a worker that stayed dense, but retained memory can also change the next demand. Only live reruns establish the outcome.

Use src/material.py and the pinned src/run.py, src/job.py, src/capture.py and src/validate.py. The only change in the copied src/slack.py is a cap of 0.0625 GiB instead of 0.25 GiB, SHA-256 f0c03a0fbb276fbf0414f4cf988ab725118453740e0ba26d2229922b6495bfcf. The planner leaves interpreter reserves alone and subtracts the largest possible simultaneous cohort, accounting for the larger of each single and paired allowance. Each dense job gets at most three quarters of the positive remainder divided by the maximum concurrent dense job count, capped as above. Insufficient headroom gives zero. The rule skips disk reservations, forced worker counts, incomplete plans and nonautomatic factorization. No allocator trimming, change to copy tests, smaller original grants or increase in the memory budget.

All runs used global meshes, four total CPUs, 361 azimuths, VV and HH, automatic factorization, batches of 256 and 105. The baseline control is unchanged automatic (four workers except on Held), two is unchanged explicit two workers and four is the corresponding four-worker control, small uses the bounded cap with automatic width. Each sweep ran alone, first control, two, four where included, small, then in reverse order. The impedance screen used the first order only. Capture runs were separate and untimed for comparison. Timing includes worker execution. Process-tree RSS is sampled and can double-count shared pages. See the CSV for proportional and private peaks. Stage seconds are summed over frequencies and can overlap. Rank and retained or request counts in the CSV cover compressed factors, with zero where the instrumentation had none.

* Roomy and tight use magnet.geo at 1 to 10 GHz in 1 GHz increments and budgets of 6 and 4.3 GiB.
* Pair uses pair.geo at 1, 3, 5, 7, 8 GHz and 6 GiB. IBC uses ibc.geo at 1 to 6 GHz and 6 GiB.
* Held is a fresh control fixed after inspecting the original geometries. Use magnet.geo replacing both instances of each corner (0.046, 0.106) and (−0.069, −0.059) by (0.072, 0.087) and (−0.091, −0.053). Set relative permittivity to 5.2−0.18i and permeability to 1.17−0.05i. Input SHA-256 7ba24a4f36d5d6c3a9862877352e6aef58efb739fca99b4a913ea9de04e4c0ae. Use 1.3, 2.2, 3.6, 4.15, 6.75 and 7.9 GHz at 4.6 GiB.

## Measurements

The two retry columns count failed attempts inside a solve and deferred frequencies returned to the parent, respectively. Counts are totals over the timed runs. RSS and seconds show medians and ranges. A single value is one observation.

| Sweep | Arm | Extra MiB per dense job | Seconds | Range | Peak MiB | Range | Backend retries | Parent retries |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| roomy | control | 0.0 | 18.55 | 18.02–19.07 | 1003 | 981–1024 | 18 | 0 |
| roomy | two | 0.0 | 12.71 | 12.62–12.80 | 692 | 668–716 | 0 | 0 |
| roomy | small | 64.0 | 9.16 | 8.98–9.33 | 1117 | 1111–1122 | 0 | 0 |
| tight | control | 0.0 | 22.47 | 20.94–23.99 | 850 | 841–858 | 14 | 0 |
| tight | two | 0.0 | 12.85 | 12.50–13.19 | 697 | 688–707 | 0 | 0 |
| tight | small | 0.0 | 19.87 | 17.88–21.86 | 837 | 829–846 | 16 | 0 |
| pair | control | 0.0 | 13.02 | 12.35–13.69 | 853 | 819–888 | 4 | 0 |
| pair | two | 0.0 | 7.34 | 7.14–7.54 | 648 | 645–650 | 0 | 2 |
| pair | small | 64.0 | 5.79 | 5.63–5.96 | 888 | 879–896 | 0 | 0 |
| held | control | 0.0 | 9.37 | 9.33–9.41 | 357 | 348–365 | 0 | 0 |
| held | two | 0.0 | 6.73 | 6.65–6.80 | 569 | 558–579 | 0 | 0 |
| held | four | 0.0 | 9.34 | 9.25–9.44 | 741 | 724–757 | 4 | 0 |
| held | small | 0.0 | 9.52 | 9.39–9.64 | 368 | 367–369 | 0 | 0 |
| ibc | control | 0.0 | 7.37 | 7.37 | 740 | 740 | 0 | 0 |
| ibc | two | 0.0 | 9.05 | 9.05 | 492 | 492 | 0 | 1 |
| ibc | small | 64.0 | 5.65 | 5.65 | 801 | 801 | 0 | 0 |

The magnetic case at 6 GiB ran 51% faster than automatic and 28% faster than two workers. Median RSS rose by about 11% against automatic. On the lossy pair, time fell 56% against automatic and 21% against two workers. Both two-worker pair runs deferred 1 GHz after a copy refusal. At 4.3 GiB, the cap provided zero additional bytes. Its timing variation from automatic has no attributable benefit. Two workers were 43% faster than automatic and used 18% less peak RSS there. The impedance control had zero automatic backend retries, so no reliable speed claim follows from its single timing.

**A counterexample to an automatic speed claim.** On Held the main planner's summed cost was 4.75034 under its 8.0 spawn cutoff. Both automatic arms executed sequentially. The cap was inactive. An explicit two-worker control took 6.73 s instead of 9.37 s, with median RSS rising from 357 to 569 MiB. Four workers retried twice per sweep, used 741 MiB and took 9.34 s. A prospective test of the dispatch rule should include both controls. Choosing the best observed time after solving would overstate the gain from any deployable rule.

## Numerical and resource verification

* All 29 timed and five capture sweeps finished with all requested fields and quality gates passing. Compare 182,666 complex values including repeats to fresh direct-RHS dense solutions at identical meshes and frequency scope. The worst normalized error was 6.84e−11 for VV and 3.15e−11 or less for HH. No field exceeded 1e−10 of the corresponding reference peak. Maximum condition estimate was below 138,000. Magnitude and phase differences were below 7.18e−9 dB and 7.21e−8 degrees. No sample reached −80 dB.
* For each of five candidate captures, test all rows of every returned current column against a separately assembled dense matrix. The 26,714 column checks include two budgets for the same 10 frequencies. Maximum physical error was 1.01e−14 and maximum equilibrated error 1.26e−13 or less. Zero exceeded 1e−12. Timed currents were not captured. Both timed tight runs differed from their own capture in field digest as the fallback mix varied. They passed every direct field comparison. All other small-arm timed fields matched their respective captures bitwise.
* The first Held attempt had no worker-captured currents because the solver ran in the parent. Discarded that attempt and repeated all timed arms with a new four-worker control. For the separate capture, recorded the unchanged parent sweep solver inputs and outputs instead, asserting four batches per frequency of widths 256, 105, 256, 105. The original validator then checked the recorded inputs, angular counts and errors. The serial rows report one process with blank pool reservation and plan counts.
* Verified pool reservations against each budget. A separate 10,000-plan deterministic randomized check of the cap passed, with 4,788 positive grants, including 2,363 partial ones. No original grant decreased or compressed job changed. For each positive grant the highest simultaneous total remained within the supplied capacity. Invalid dimensions and declared disk scratch suppressed the increment.
* Reproduce the bound check using Python random.Random with seed 19025. Draw width uniformly from integers 1 through 8 and count from 1 through 13. For each job draw the allowance uniformly from 0.1 to 3 GiB, then choose dense or compressed uniformly in that order. With probability 0.2 add a paired allowance uniform from 0.1 to 3.5 GiB. Sum the largest width maxima via math.fsum, then add a uniform draw from −0.15 to 0.6 GiB for capacity. Also check zero, negative one, infinity and NaN as primary grants and a one-byte disk request.

Evidence is limited to one Linux host, short material sweeps, one or two repetitions, modest condition numbers and fixed meshes. These checks measure numerical agreement. They do not establish physical convergence, deep-null phase, equal Windows effects or faster airfoil execution. Do not promote a policy until the Windows baseline, explicit two-worker comparison and a separate disk-availability study are in hand.

CSV SHA-256 c442ac04d74dbe8e8b067931ecd188fd48da15c541c9b3297d4d8ffdb2c48ad2
