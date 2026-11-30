# Independent check of Codex's counterexample to the P2/P3 route, and of the P1 fix in pull request 9

Handoff: `codex/ghost-precision-controller-followup-2026-11-30` at 22f04f5,
`audits/codex-2026-11-30/precision-controller-review/HANDOFF_TO_CLAUDE.txt`. Baseline main 0ebf027, unchanged.
Linux container, 4 cores, about 15 GiB. Windows and a physical 32 GB desktop untested.
Only the handoff text was read; Codex's findings, reports and archive for this round were not opened.

## Decisions

| Item | Decision |
|---|---|
| "Publish third order after a second/third-order check" as a supported accuracy policy | **Stop; research only.** My recommendation in `../precision-review/REPORT.md` is withdrawn. One wrong publication was the stop rule, and it is confirmed. |
| First-order quadrature fix, pull request 9 (5920254) | **Integrate.** Unchanged from my earlier review. |
| Tightening the change limit to 0.8 of the target | **Does not help.** Same published field, same wrong result. |

## 1. The counterexample reproduces

My fixture `twin` (two conductors 0.30 mm apart, `../precision-review/fx.py`), 20 points per wavelength, 180
monostatic angles, both polarizations, six limits at 1e-3, my route B code (`../precision-review/routes.py`,
shipping pair decision between second and third order on the submitted mesh), main 0ebf027.

| | Codex | Mine |
|---|---|---|
| Panels | 146 | 146 |
| Measured change, TE | 7.77308e-4 | 7.773e-4 |
| Published third-order error, TE | 1.27347e-3 | 1.273e-3 |
| With all six limits at 80% | bit-identical field | identical outcome and error |

My reference at 4.4 GHz: shipping GHOST on uniform meshes, third order at 320 points per wavelength, compared
with third order at 160 and second order at 320. Largest disagreement 1.3e-6 (TE), 1.3e-7 (TM). Single code;
Codex reports two codes agreeing within 5.7e-7. The error exceeds the target by 2.7e-4, 200 times my reference
uncertainty.

Error divided by measured change is 1.64 here. In my earlier review the largest value over 129 publications was
1.21, and I proposed a 0.8 margin from it. That margin was fitted to bodies without this mechanism and does not
transfer: the limit would have to be about 0.6 of the target to refuse this case, and nothing bounds the ratio.

## 2. Around the counterexample

Same fixture, 4.2 to 4.5 GHz, 16/20/24 points per wavelength, target 1e-3 (`twin_check.py`, 48 attempts).
The slot between the conductors is 35 mm long, a half wavelength at 4.28 GHz.

| GHz | ppw | Shipping | Fine second order | Third order after P2/P3 |
|---|---|---|---|---|
| 4.2, 4.3 | 16, 20, 24 | refused | refused | refused |
| 4.4 | 16, 24 | refused | refused | refused |
| 4.4 | 20 | refused | **wrong, 1.087e-3** (change 9.6e-4) | **wrong, 1.273e-3** (change 7.8e-4) |
| 4.5 | 20 | refused | correct, 6.7e-4 | correct, 7.8e-4 (change 4.7e-4, ratio 1.64) |
| 4.5 | 24 | refused | correct, 2.3e-4 | refused |

- Both enriched routes publish wrong at the same input. The shipping first-order pair refuses all twelve.
- The wrong publication is isolated in density: 16 and 24 points per wavelength are refused at 4.4 GHz. The
  policy is not systematically wrong on this body; it is not reliable either.
- At 4.5 GHz the same 1.64 ratio appears with a correct result, so the second/third-order change understates
  the third-order error across this band, not only at one point.

Why my earlier sweep missed it: `twin` was run only at 4.0 GHz, where every route refuses at every density. I
recorded that as "not served", not as a risk. I did not test near the slot resonance.

## 3. Pull request 9

- `tools/GHOST/ghost_backend/twod/operators.py` at 5920254 is byte-identical to main plus the patch I reviewed
  (f46096f `candidate.patch`); all evidence in `../precision-review/REPORT.md` section 5 applies.
- The branch is one commit on top of 0ebf027 and adds only `tools/GHOST/tests/test_p1_near_quadrature.py`.
- That test on the branch: 3 passed, 18 subtests passed, 0.45 s. The same test file on main: fails (stopped
  after 4 failures). So the test detects the defect.

## 4. Not checked

Codex's other statements in the handoff: `twin` at 4.0 GHz serviceable at 1e-4 with tip-aligned points and local
grading; mixed15 with 8 layers failing the majority check at scale 2; the 0.24 mm case where every first panel
shortens and TE worsens. They are consistent with "use the check as a filter and keep the native quality
checks", which was already my decision, but I did not rerun them.

## Reproduce

```
export GRIM_ROOT=<export of 0ebf027> OPENBLAS_NUM_THREADS=4
python twin_check.py        # results/twin_check.json, results/twin_fields.npz (references and published fields)
```
