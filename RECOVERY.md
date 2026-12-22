# Tiled recovery and injected failures

## A retained check can accept an inaccurate operator

**Keep the unguarded tiled path open as a numerical issue.** The ordinary hierarchical candidate passed the tested sweeps. Deliberately rejecting the fit on `extreme` reproduced 361 failing VV columns at each thread count. There was no physical or field violation on the tile test. Every angle still has to pass the equilibrated bound. The initial software checks returned success, as they had on some ordinary control failures.

The reproducer uses `extreme` at 1 GHz, P1, 768 sides per interface, 3,072 unknowns and the first validation seed sequence. Use both channels, batches 256 + 105. [Reproduce](REPRODUCE.md) · [Per-angle data at one thread](results/angles/tile1-extreme.csv) · [Four threads](results/angles/tile4-extreme.csv)

The ordinary candidate is `bare` after forced fit rejection. `solve` enables the separate transmission solve check. `checked` adds a test comparing each approximated row to its own exact tile row while that uncompressed data is still available. A failed tile reverts to its exact payload within the normal admission and storage limits. These are distinct research builds.

| T | Case | Arm | P/Q/F | Peak q | Peak field | Low rank / blocks | H MiB | Inverse MiB |
|---|---|---|---|---|---|---|---|---|
| 1 | extreme | bare | 0/361/0 | 1.8e-12 | 4.29e-11 | 64/128 | 259.54 | 61.60 |
| 1 | extreme | solve | 0/361/0 | 1.8e-12 | 4.29e-11 | 64/128 | 259.63 | 61.60 |
| 1 | extreme | checked | 0/0/0 | 5.89e-13 | 4.31e-11 | 0/128 | 288.84 | 61.60 |
| 1 | insert | bare | 0/0/0 | 6.32e-15 | 1.19e-13 | 8/32 | 97.44 | 35.17 |
| 1 | insert | checked | 0/0/0 | 4.64e-16 | 1.2e-13 | 0/32 | 100.25 | 35.17 |
| 1 | shield | bare | 0/0/0 | 3.65e-16 | 1.69e-14 | 0/32 | 85.21 | 15.13 |
| 1 | shield | checked | 0/0/0 | 3.65e-16 | 1.69e-14 | 0/32 | 85.21 | 15.13 |
| 1 | stack | bare | 0/0/0 | 4.52e-14 | 6.73e-13 | 15/32 | 106.69 | 43.96 |
| 1 | stack | checked | 0/0/0 | 2.77e-14 | 6.76e-13 | 0/32 | 115.39 | 43.96 |
| 4 | extreme | bare | 0/361/0 | 2.05e-12 | 4.74e-11 | 62/128 | 261.46 | 61.87 |
| 4 | extreme | solve | 0/361/0 | 2.05e-12 | 4.74e-11 | 62/128 | 261.55 | 61.87 |
| 4 | extreme | checked | 0/0/0 | 6.24e-13 | 4.78e-11 | 0/128 | 288.84 | 61.87 |
| 4 | insert | bare | 0/0/0 | 3.48e-15 | 1.03e-13 | 8/32 | 97.63 | 35.17 |
| 4 | insert | checked | 0/0/0 | 4.65e-16 | 9.96e-14 | 0/32 | 100.25 | 35.17 |
| 4 | shield | bare | 0/0/0 | 4.11e-16 | 1.98e-14 | 0/32 | 85.21 | 15.13 |
| 4 | shield | checked | 0/0/0 | 4.11e-16 | 1.98e-14 | 0/32 | 85.21 | 15.13 |
| 4 | stack | bare | 0/0/0 | 4.66e-14 | 6.9e-13 | 15/32 | 106.10 | 43.96 |
| 4 | stack | checked | 0/0/0 | 2.77e-14 | 6.83e-13 | 0/32 | 115.39 | 43.96 |

The solve-only variant returned the same field bytes as the bare route at the corresponding thread budget. Its internal retained error stayed below the trigger. The full original-system residual was larger because of the operator approximation. The separate row guard drove that contribution down to roundoff. On `extreme` it retained no low-rank tiles in either channel. Two complex128 dense coefficient matrices alone occupy 288 MiB, compared with 288.84 MiB of reported checked operator storage. Inverse, scratch and process peaks are separate. A similar move toward dense storage is visible on other guarded transmission inputs.

| T | Arm | Retained q | Approx. q | Internal before | Commit MiB | WS MiB | Assembly s | Observed s |
|---|---|---|---|---|---|---|---|---|
| 1 | bare | 5.9e-13 | 1.68e-12 | — | 392.50 | 353.89 | 7.309 | 12.243 |
| 1 | solve | 5.9e-13 | 1.68e-12 | 5.93e-13 | 392.19 | 353.93 | 6.983 | 11.856 |
| 1 | checked | 5.89e-13 | 2.02e-16 | 5.93e-13 | 403.80 | 364.88 | 7.150 | 11.553 |
| 4 | bare | 6.24e-13 | 1.88e-12 | — | 716.28 | 367.16 | 5.054 | 9.353 |
| 4 | solve | 6.24e-13 | 1.88e-12 | 6.24e-13 | 715.41 | 365.91 | 5.104 | 9.570 |
| 4 | checked | 6.24e-13 | 1.99e-16 | 6.24e-13 | 728.95 | 377.04 | 5.129 | 9.018 |

The internal before column is a solve-time check on the retained operator. The two q terms use the original dense reference on the complete delivered answers. Forced assembly includes an intentional early refusal. Observed seconds include instrumentation and temporary writes. They cannot predict the cost of a late numerical rejection after a long fit. See [layouts and admission](results/layouts.csv), [all stages](results/stages.csv) and [per-run resources](results/resources.csv). Temporary occupancy is sampled. The largest observed temporary footprint during forced tiles was 144.00 MiB.

## Fourteen scenarios per build

The fixed research driver injected each event in a new one-thread process with a 2 GiB budget on `insert`, except for `clean` on `extreme`. The ordinary candidate and the separate checked build took the same routes. The final two columns are independently recomputed equilibrated peaks on returned answers. A dash means the scenario deliberately stopped without a delivered solution.

| Mode | Case | Observed outcome | Cause | Tile admits attempted | Corrected | q new | q checked |
|---|---|---|---|---|---|---|---|
| plan | insert | MemoryError | — | 0 | 0 | — | — |
| cancel | insert | KeyboardInterrupt | — | 0 | 0 | — | — |
| tear | insert | OperatorIntegrityError | — | 0 | 0 | — | — |
| auto_dual | insert | MemoryError | OperatorIntegrityError | 1 | 0 | — | — |
| bad | insert | TransmissionCorrectionRejected | — | 0 | 0 | — | — |
| nan | insert | TransmissionCorrectionRejected | — | 0 | 0 | — | — |
| auto_dense | insert | cpu | — | 0 | 0 | 1.07e-16 | 1.07e-16 |
| auto_bad | insert | cpu | — | 0 | 0 | 1.05e-16 | 1.05e-16 |
| projection | insert | cpu_hmatrix | — | 0 | 0 | 7.09e-13 | 7.09e-13 |
| clean | extreme | cpu_hmatrix | — | 0 | 43 | 7.16e-14 | 7.16e-14 |
| fix | insert | cpu_hmatrix | — | 0 | 722 | 5.51e-16 | 5.51e-16 |
| fit | insert | cpu_compressed | — | 1 | 0 | 6.32e-15 | 4.64e-16 |
| reserve | insert | cpu_compressed | — | 2 | 0 | 6.32e-15 | 4.64e-16 |
| auto_tear | insert | cpu_compressed | — | 1 | 0 | 6.32e-15 | 4.64e-16 |

* `plan` preserves an early memory stop. `cancel` propagates interruption from the first fill. `tear` detects block damage. `auto_dual` retains the integrity cause when the recovery memory request is deliberately refused.
* `bad` and `nan` reject ineffective and nonfinite corrections. `auto_bad` uses its prearranged dense retry. `auto_dense` takes the admitted dense route after damage. `fix` alters the direct solve and requires recovery of all 722 columns.
* `fit`, `reserve` and `auto_tear` use the tiled backend after injected fit, reservation and integrity problems. `projection` checks the alternate validation route on `insert`. `clean` tests the normal difficult case. The injection driver uses its own fixed validation draw and direct RHS where specified.

All 12 intended stops and 16 deliveries were observed. All 11,552 delivered columns across both builds passed the three limits in independent replay. The damaged or interrupted attempts are never spliced into a successful answer. These tests exercise controlled paths. They do not establish behavior under real host exhaustion, a full spool, arbitrary damage or an arbitrary late failure. [Trace and warnings](results/injections.csv) · [New return checks](results/angles/fault-new.csv) · [Checked return checks](results/angles/fault-checked.csv)

**Decision.** Keep the accurate fallback conditional on explicit resource admission. A solve-only guard is insufficient in this example. If a safe, accurate route cannot be admitted, preserve an explicit refusal. Investigate how to compress weak tile rows economically and test that rule independently on held-out inputs. No change to tolerances, forecasts, cutoff, defaults or production dispatch follows from these checks.
