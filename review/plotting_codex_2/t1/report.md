PLOTTING INVESTIGATION (Codex): T1, Can Mask Cut recover a feature within 3 dB?

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. Scripts and results on `review/plotting-codex-2` in [review/plotting_codex_2/t1](https://github.com/14cole/20261028_GRIM/tree/291e12f36d98236a28aa77a4c423ad49f664d382/review/plotting_codex_2/t1) at `291e12f36d98236a28aa77a4c423ad49f664d382`. Linux x86-64, Python 3.12.14, pinned requirements, offscreen Qt, single BLAS thread. From root after setup, run this one command for all findings.

```sh
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST" D=review/plotting_codex_2/t1 && .venv/bin/python "$D/study.py" && .venv/bin/python "$D/controls.py"
```

**Answer**

Use a matched complex with/without difference when you can hold the background fixed. With just one run, check the proposed cut against a line and point fit if the geometry and illumination justify it. For this isolated, nonresonant line, start with 2–4 in of clear margin at 4 GHz bandwidth. Give a resonator room for its delayed return, and reject a cut as evidence of a 3 dB match if another unresolved contributor is plausible. Check each look and frequency, including broadside.

[Signed errors](https://github.com/14cole/20261028_GRIM/blob/291e12f36d98236a28aa77a4c423ad49f664d382/review/plotting_codex_2/t1/errors.png) · [Distance and margin map](https://github.com/14cole/20261028_GRIM/blob/291e12f36d98236a28aa77a4c423ad49f664d382/review/plotting_codex_2/t1/map.png) · [Per-sample CSV](https://github.com/14cole/20261028_GRIM/blob/291e12f36d98236a28aa77a4c423ad49f664d382/review/plotting_codex_2/t1/per_sample.csv)

**Reference.** Integrating a unit broadside field uniformly over length L gives sinc(2 f L sin a / c), normalized with π. Multiply by 1/(1 + 2j Q (f/10 GHz − 1)) for ringing. Add a point of amplitude 10^(level/20) with round-trip phase −4π f d cos a / c. Default 24 in, ±15° by 0.5°, 8–12 GHz by 50 MHz, 20 in behind, zero extra phase, rectangle extending 4 in each way. Expected Include is the line alone. Score 20 log10 |Include/line| on the inner 80% of each axis including endpoints and down to −30 dB of line peak. No independent-sample inference. All repeat commands above run both scripts.

**T1.1 · limit · GRIM_Backend/isar/masking.py L251–277, L319–327 and mask_operator.py L116–154** — See paths.csv and per_sample.csv. Residual checks the entire field. Exclude receives the remainder by construction. Same vertices gave equal results through both public image routes and directly through PolarFit.

| Case | Fit error | Within ±3 dB | Over 5 dB absolute | Median / P90 absolute dB | Broadside median absolute dB |
|---|---:|---:|---:|---:|---:|
| Alone | 0.041% | 100% | 0% | 0.41 / 0.80 | 0.41 |
| Q40 | 0.049% | 36.5% | 33.4% | 3.83 / 7.02 | 3.50 |
| +10 dB | 0.050% | 59.0% | 19.7% | 2.42 / 6.45 | 0.30 |
| +30 dB | 0.050% | 9.8% | 84.5% | 14.15 / 22.50 | 1.54 |

At 10.5°, 8.4 GHz with +30 dB, got +1.61 dB vs −29.56 dB relative to line peak. At broadside, 10 GHz, Q40 gave −7.64 vs 0 dB. I did **not** reproduce all the supplied percentages or the broadside claim. Halving both steps gave 100/36.8/62.6/11.8%. Original step sizes, resonance law and phase were unspecified. The 21 test_mask_cut tests passed. The guide's point example uses an average and a different geometry.

**T1.2 · limit · same split, study.py L30–59 and L88–119** — See summary.csv, 320 scenes × 7 margins. Expect 100% if place alone suffices.

* Without a neighbor 1 in gave 81.5%, 2 in gave 100%. At 4 in and Q 5/10/20/40/80, got 100/100/79/37/27%. The amplitude decay length cQ/(2π f₀) is 7.51 in for Q40. Try at least 1.5 decay lengths here. At 12 in Q40 passed 100%, Q80 only 59%.
* Four phases in quadrature, 4 in margin, point 20 in behind at 0/+10/+30 dB gave about 93/60/9%. At 40 in still only 25% for +30. Wider masks can admit more leakage. Even at fixed distance compare several margins. A 3 dB guarantee for arbitrary phase requires keeping an additive error below 29.2% of the local line amplitude, about −70.7 dB relative to a +30 dB point when the line is at −30 dB.
* +10 dB, zero phase, varying one factor. Bandwidth 1/2/4/6 GHz gave 18/67/59/88%. Half-sector 5/10/15/25° gave 89/73/59/69%. Length 6/12/24/36 in gave 87/76/59/53%. Changing the score domain changes which sidelobes count. For the isolated line at peak-to-complex-RMS white noise ratios 15/25/35/45 dB, five seeds averaged 73/98/100/100%. A higher pass fraction in noise can reflect accidental cancellation.

**T1.3 · better method · study.py L121–133, controls.py L7–30, compared with masking.py L268–269** — See controls.csv. Fit two complex coefficients independently at each frequency, projecting the known uniform line off a known point steering vector. No Q or amplitude supplied. Use the line directly, or remove the fitted point before cutting.

| Same scored cells | Alone | Q40 | +10 | +30 |
|---|---:|---:|---:|---:|
| Acquire ±25°, 7–13 GHz then crop cut | 100% | 36.8% | 91.4% | 42.0% |
| Remove fitted point then cut | 100% | 36.5% | 100% | 100% |
| Joint fit or exact background subtraction | 100% | 100% | 100% | 100% |

The matched examples are positive controls. Joint fit costs two columns per frequency, about 0.2 ms median here, but with a 0.25 in transverse point position error at +30 it passed only 5.3%. With illumination ramping from 0 to 2 along the line, joint passed 51%, ordinary cut 100%. Wider acquisition costs 12,221 vs 4,941 samples and worsened +30 at 5 in from 3.5% to 0.7%. Subtraction costs a second run and adds independent noise. At 25 dB peak SNR, isolated line, it passed 48%. With +30 dB background, even 0.1° reference phase drift left only 49% within 3 dB.

**T1.4 · better method with an identifiability limit · study.py L121–141 vs masking.py L263–267** — See screen.csv. Report the larger absolute dB difference from Include to either endpoint of the predicted line magnitude interval. Radius = twice fitted residual RMS × absolute line template / norm of its component orthogonal to the point. Flag if above 3 dB. Uses measured samples and assumed geometry only. Truth used to grade. The radius assumes white noise and a valid model.

In 40 separate random matched-model scenes the estimate covered 50,332/50,396 absolute errors. It cleared 20,035 samples, none wrongly, and withheld 3,710 good samples. **Counterexample** — add a parallel 0.85-amplitude line 0.01 in behind the first. It cleared all 2,239 and every one was wrong (median cut error 5.52 dB). The second line belongs to the mask but not to the requested feature. At exact coincidence the same samples admit infinitely many splits.

**Proposed change and limits.** Provide per-sample differences and a conditional model check as an optional analysis, with assumptions in the guide. Do not use the fit residual as a separation tolerance. No plotting arithmetic fault established. Unknown prevalence on real panels, no multipath or coupling in this additive test, no claim about arbitrary gaps or blind position recovery. A phase-stable paired reference, independent illumination estimate or repeat at changed geometry could overturn an individual verdict. In summary.csv the screen columns apply only to cut rows. Times are illustrative, not UI benchmarks.
