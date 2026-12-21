# G2D-0022 · independent review

**Reviewer:** claude · **Date:** 21 December 2026 · **Candidate reviewed:** evidence tree `876793169bad078cf49594c46871fb395aac7e2d` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a research record. No integration decision.** Both studies reproduce here. Neither is ready as written: the mixed-plan rule gives the same result as asking unchanged main for two workers and misses sweeps where two workers win; the buried-interface boost removes every all-row residual miss I could provoke but still leaves field misses on gate-passing requests near the condition limit.

Everything below was executed directly on Linux x86-64 (4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1) in scratch exports of main at the pin. Windows and macOS were not tested. The airfoil sweep was not rerun.

## A. Mixed frequency scheduling

**Verdict: the timing gain is real; the new planning rule is not what produces it.**

| Sweep (study fixture, cap) | main automatic | main, two workers requested | candidate rule | candidate, padding removed |
|---|---|---|---|---|
| Impedance body, 1/2/3/4/42 GHz, 6.2 GiB | 53.8, 57.0 s | 44.6 s | 44.2, 46.8 s | 45.0 s |
| Magnetic body, 2/4/6/8/47/48 GHz, 8.5 GiB | 74.3, 78.9 s | 65.4, 66.7, 60.2 s | 56.9, 63.0, 60.0 s | 60.9, 65.3 s |
| Unequal lossy pair, 2/4/6/8/39/40 GHz, 6.4 GiB | 184.2 s | 88.1 s | 86.6 s | not run |
| Impedance body, 1–12 and 42 GHz, 6.2 GiB (mine) | 61.2 s | **51.7 s** | 60.7 s (rule did not fire) | — |
| Impedance body, 26/29/32/42 GHz, 13.68 GiB (mine) | 115.9 s | **108.6 s** | 117.1 s (rule did not fire) | — |

* Study rows reproduce in direction and size (study: 64.3→48.2, 74.3→67.6, 180.8→92.1 s).
* Requesting two workers on unchanged main matches the candidate within run-to-run spread on all three study fixtures. The value is the team width, as the study itself suspected from the airfoil.
* The rule is conservative. On my two extra sweeps it kept the four-worker plan while two workers were 15.5% and 6.3% faster. I found no sweep where the rule fired and lost. That is a missed gain, not a regression.
* Copy padding: on this host it **did** stop dense refusals on the magnetic body (0 failed attempts in 3 of 3 candidate runs; 2–3 failed attempts in all 5 runs without padding), and did not on the pair (4 failed attempts with padding). The study reported it never helped. The effect is host- or run-dependent and worth about 4 s here, inside the timing spread.
* Safety checks that held in all 25 sweeps: returned order and coverage (asserted per sample), finite fields, peak reserved memory under the cap (3.43/6.2, 6.00/8.5, 5.75/6.4 GiB), gate status identical between arms per frequency.
* Field differences against main automatic: at most 1.7e-14 where the realized backend was unchanged; up to 9.6e-13 (magnetic) and 6.8e-11 (pair, 8 GHz) where a planned dense job finished compressed after a refusal. All under 1e-10, but the pair figure is close and comes from the fallback, not from the plan.

**Preserved failed gates.** The pair fails the gate at 39 and 40 GHz on every arm (condition 8.6e6 and 9.1e6 in the study's table; gate False here on main, two-worker main and candidate). The speed-up on that sweep is a speed-up of a failing request.

**Limits.** One host; one to three timings per cell; `cores == 4` is the only width the rule accepts and the only one tested; no fault injection, cancellation or recovery-directory runs by me; no new asymmetric geometry (my two extra sweeps reuse the study's impedance outline with different frequency lists).

**Smallest next experiment.** Drop `_mixed_plan` as a separate estimator. On unchanged main, compare automatic against a forced two-worker plan on the same five sweeps plus the airfoil, three repeats each in alternating order, and record which sweeps the existing width search would need to change its choice for. If the dense refusal under two workers is the remaining cost, measure the dense job's real allocation against its grant in one worker.

## B. High-contrast buried-interface fitting

**Verdict: a large, cheap improvement that is confirmed on unseen shapes, and not sufficient for the field criterion near the condition limit.**

Method: my own all-row audit. A dense direct pass supplies private copies of the matrices and the reference fields; the forced-compression pass is then checked on all 361 columns of each polarization (physical and equilibrated backward error against the dense matrix) and on every field (peak-normalized, 1e-10). The study's weighting hook was read and used unchanged for arms W (weighted fit) and I (W plus the interface boost) on main plus `correction.patch` (sha256 verified).

| Arm | Requests | Gate-passing | Fully clean | With residual miss | With field miss | Worst field (gate-passing) |
|---|---|---|---|---|---|---|
| main, standard fit | 4 | 4 | 0 | 4 | 4 | 1.57e-07 |
| correction + W | 24 | 20 | 13 | 1 | 7 | 4.88e-10 |
| correction + I | 30 | 25 | 22 | **0** (18,050 columns) | **3** | 3.27e-10 |

* The study's headline reproduces to the digit: grain, core permittivity 400, 1.13 GHz, 1,040 unknowns: main 3.5e-11 equilibrated, 1.55e-08 field, 657 and 496 misses; I gives 8.8e-15, 1.20e-12, 0 and 0.
* Confirmed on shapes the study did not use: my oval core (1,280 and 3,040 unknowns, 1.0–2.5 GHz, seeds 0, 7, 33, 61), a three-core body, nested cores, magnetic core, lossy core, a magnetic shell with magnetic core, and core permittivity 30. At 3,040 unknowns on the oval, W alone has 255 residual misses (1.15e-12) and 208 field misses; I has none (8.0e-12).
* The rule is a strict no-op below its threshold (core permittivity 26: I identical to W) and on a small body solved outside the hierarchical path.

**Numerical exceptions that pass the gate (new counterexamples).**

| Request | Unknowns | Condition | main standard | W | I |
|---|---|---|---|---|---|
| Grain, core 400, **1.90 GHz** | 1,200 | 9.96e5 | 1.57e-07, 686 fields | 3.16e-10, 124 | **3.27e-10, 150 fields** |
| Grain, core **900**, 1.13 GHz | 1,040 | 4.17e5 | 1.74e-08, 651 | 1.56e-10, 80 | **1.65e-10, 32** |
| Nested cores (120−6j, 400), 1.50 GHz | 1,500 | 9.64e5 | 1.74e-10, 76 | 1.11e-10, 10 | **1.10e-10, 10** |

* In all three, I passes every all-row residual check (equilibrated 1.1e-13 to 6.0e-13). The misses are in the fields only.
* The dense reference is not the cause: one refinement step with extended-precision residuals moves the dense solution by 2e-13 or less (1.3e-12 on the nested case).
* The 1.90 GHz miss is stable across seeds 7, 33 and 61 (151–157 fields), unchanged by a stronger boost (cap 12, exponent 0.5) and by a 1e-13 fit tolerance. It is absent at 1.88 and 1.92 GHz (condition 4.3e5 and 7.5e5). It is a narrow resonance where an equilibrated residual of 1e-13 is amplified about 3,000 times. Better fitting weights cannot fix that; a tighter residual or a condition-aware field criterion can.
* The study's own counterexample was above the condition limit (3.02e6, gate False). These three are below it. The first also shows main's standard fit passing the gate with a 1.57e-07 field error, ten times the previous worst.

**Cost.** Solve-pass time, 3,040 unknowns, one thread: grain W 16.1 and 15.7 s against I 16.0 and 16.6 s; oval W 13.0 s against I 13.6 s. That is +2% to +5%, below the study's +17% on its cylinder. I did not measure memory or retained bytes; the study's +26% peak and +68% retained figures are unverified by me.

**Limits.** Forced compression only; the automatic path picks dense LU at these sizes, so no shipped result is shown wrong here. Sizes up to 3,040 unknowns. P1 only. The boost rule's constants (jump 8, exponent 0.25, cap 6) were tuned on the study's fixtures; my sensitivity check is one point.

**Smallest next experiment.** On the 1.90 GHz grain request with arm I, add one residual-correction pass on the compressed solve and record whether the equilibrated residual drops to about 1e-15 and the 150 field misses clear, at what cost. If they do, repeat on the other two exceptions and on the study's 4,800-unknown case.

## Candid weaknesses of this review

* Timings are single-host with small samples; a 4 s difference is not resolved.
* The scheduling patch was tested by running sweeps, not by exhaustive plan enumeration.
* I used the study's weighting hook rather than an independent reimplementation; an error in it would affect both of us. The audit and the reference are mine.
* No Windows or macOS data.

Evidence: branch `claude/stoic-johnson-3i6k4f`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0022-review/`.
