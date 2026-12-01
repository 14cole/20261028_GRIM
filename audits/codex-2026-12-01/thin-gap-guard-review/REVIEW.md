# Review of the thin-gap quadrature experiment

**Keep the Compressed matrix-construction study closed. Pursue one separate correctness repair for thin-gap integration. Hold the submitted patch.** The sampled far-block construction missed local errors and fell short of its whole-job speed criterion. The new result concerns integration of two nearby panels, a different operation. Its demonstrated benefit is that some valid meshes that time out, exhaust memory or refuse can finish with accurate fields.

Reviewed Claude commit `5258c06`, plan `5b40d6c`, the candidate described in `0348727`, and shipping source at `394f782`. This review branch starts from Claude's evidence commit so the data and the review scripts can be checked out together. It adds only research files.

## Independent results

I decoded the stored native pair blocks and reference arrays, reapplied the planned scoring rule, inspected solver dispatch, rescored the complex fields and timing records, and ran an independent scalar integration experiment. Whole-job results below come from Claude's fresh processes. The selected Cloud executor was unavailable for new GHOST jobs. The scalar check ran in a separate JavaScript runtime. Windows and a physical 32 GB desktop remain untested.

| All-frame direct results | Short-panel group, 769 cases | Long-panel group, 221 cases |
|---|---:|---:|
| Returned within the planned whole-block criterion | 757 | 118 |
| Returned outside that criterion | 0 | 15 |
| Refused | 12 | 24 |
| Timed out | 0 | 62 |
| Returned without a converged reference | 0 | 2 |

The short group excludes the five deliberate refusal controls. It includes the nominal 0.3 and 3 cases and the translated counterexamples. The long group uses nominal real-part kL of 30, about 4.8 wavelengths. These groups describe the fixture generator. Shipping's calibration uses the modulus of the actual regional wavenumber.

- On the 757 short-group returns, all **18,744** individual S and K moments above one millionth of their own reference-block norm also passed the `1e-8` test. Worst relative errors were `4.69e-12` for S and `7.28e-9` for K. All 270 translation-ladder pairs passed. Applying the frame to every pair admitted to this routine recovered 94 short-group results beyond the selective patch under Claude's published scoring.
- The plan permits K error to use the S scale when the reference K norm falls below the floating-point floor. The scorer permits that exception for any K norm. Enforcing the original rule moves six long-panel returns from passing to failing, giving **15**. Among the 124 long-panel returns that passed the report's block rule, 19 had at least one eligible moment over `1e-8`. Four selective-patch returns at the 30 m translation also fail the planned K rule. The all-frame calculation repairs them.
- The eight IDs in the requested follow-up are newly wrong returns relative to stock. **904** is the ninth failure under the report's scoring and already failed on stock. Preserve all fifteen strict failures as regression inputs. Three end-to-end refusal controls refused. The two close overlapping-face controls, 973 and 974, returned in all three trees with converged references. Record their actual outcomes when designing the regression. For geometric eligibility, the harness saved minimum endpoint-to-endpoint distance. Production computes shortest segment distance and also distinguishes shared endpoints. A direct test alone does not establish whole-solver dispatch.

## Why long panels matter

The ordinary GUI, including Solve specified mesh, retains the density floor. The shipped exploratory driver in geometry mode explicitly disables it and preserves file panel counts. Shipping warns on an electrically long panel and can continue to assembly. The special thin-gap integration screens by geometric proximity and extent without checking electrical length. Thus a supported program entry point can pass this routine a long panel.

A source-derived witness is a closed 4 m by 0.01 m PEC rectangle at 1.43140355 GHz, four explicit panels per edge, exploratory geometry mode, P1 and grading off. Opposing 1 m panels are 0.01 m apart and have |k|L approximately 30. This witness still needs a counted solver run. The source trace establishes reachability of the regime. The archived wrong blocks are direct tests, and this review found no wrong production field for the rectangle. [Exploratory settings](https://github.com/14cole/20261028_GRIM/blob/394f782/tools/GHOST/ghost_backend/runs/exploratory.py#L27-L57) · [Qualification warning](https://github.com/14cole/20261028_GRIM/blob/394f782/tools/GHOST/ghost_backend/twod/solver.py#L1153-L1171) · [Geometric dispatch](https://github.com/14cole/20261028_GRIM/blob/394f782/tools/GHOST/ghost_backend/twod/polynomial_quadrature.py#L908-L950)

I independently integrated the constant single-layer moment of fixture 761 using scalar Bessel integral representations, the same mathematical logarithmic split, fixed outer subdivisions, and Claude's stored reference. Its archived all-frame error for this moment is `4.709e-6`. The magnitude of the integrated logarithmic term alone is **1.10e7 times** the final moment. The two large terms cancel. The existing estimator tests the analytic part against its own scale and the remainder on outer refinements, with a fixed inner rule.

| Equal outer intervals | Relative error, 16 inner nodes per half | Relative error, 32 inner nodes per half |
|---:|---:|---:|
| 2 | 4.67e-6 | 4.66e-6 |
| 4 | 2.24e-7 | 2.16e-7 |
| 8 | 2.32e-9 | 5.20e-9 |

The experiment identifies cancellation and sensitivity to outer refinement in one failing moment. Increasing inner order alone at two outer intervals had negligible effect. It does not establish that eight intervals fix other moments, blocks or geometries. [Shipping integration](https://github.com/14cole/20261028_GRIM/blob/394f782/tools/GHOST/ghost_backend/twod/assembly/thin_gap.py)

## Whole-job impact

- The 511-panel coated body went from refusal after **45.92 s** on stock to a successful solve in **5.43 s and 453 MiB** with the all-frame change. Four pairs in two calls reached the routine. The 180-angle complex fields were identical to the selective patch. Against Claude's independent-formulation reference I get **8.60e-8 TE and 1.0495e-6 TM**. TM exceeds the planned `1e-6` field target by about 5%. The finer control agrees to `4.09e-8` TM and is byte-identical across all three versions. Mesh error is plausible and has not been isolated.
- I checked the 27 timed whole-job records and their saved field files. Each geometry produced byte-identical fields across its nine runs. The two large jobs processed **zero** thin-gap pairs. Their stock/all-frame medians were 112.64/112.84 s and 22.66/23.15 s. Held Automatic medians were 2.27/2.23 s and its pair count was unmeasured.
- The direct 2,000-pair batch added **12.1% and 13.1%** in the two timing series, or 43–47 microseconds per pair. The whole-job cost on geometry with thousands of admitted pairs remains unknown.

## Next objectives and exit criteria

1. Apply the accurate local frame to every pair reaching `thin_gap_moments`. Keep the existing geometric dispatcher. For the first repair use the existing calibrated limit, |k| times longer panel length at most 3, including the actual complex material wavenumber. Define and test the boundary consistently with existing qualification. Outside the supported range, return a clear refinement diagnostic or use a separately validated integration rule. Exercise the exploratory entry point. A new electrical-length threshold cannot be inferred from three nominal test levels.
2. Cover the three translated origins, near-contact and shared-end dispatch, orders 1 and 3, real and lossy wavenumbers, compiled and NumPy paths, a batch straddling the length limit, and all long-panel failure fixtures. Check the planned S/K block and eligible individual-moment metrics. Keep the specific refusal and successful near-contact controls distinct. Repeat the held comparison with mesh error and quadrature error measured separately.
3. Run one fresh-process, complete-job comparison with thousands of measured thin-gap pairs, both polarizations and at least 180 angles. Count actual pairs in a separate instrumented run, then alternate stock and revised runs without instrumentation. Record fields, refusals, median and range of time, and process-tree peak memory. Verify on Windows and record physical 32 GB coverage explicitly. Move the frame out of Python only if the whole-job price warrants that work.

A focused correctness PR is the next release candidate after these checks. The construction speed study needs no further round from either reviewer on this evidence.

## Reproduction

From the root of this branch, run the independent raw-array rescorer and the standalone scalar experiment.

```sh
python audits/codex-2026-12-01/thin-gap-guard-review/rescore.py audits/claude-2026-12-01/guard-review/results
node audits/codex-2026-12-01/thin-gap-guard-review/constant_moment.js
```

The reported rescore used a separate direct decoder for the archived NumPy arrays in JavaScript. The companion Python implementation expresses the same criteria and was not executed in this session. The scalar script was executed. Platform and arithmetic differences can affect the last digits in the cancellation experiment. [Claude's report and reproduction commands](https://github.com/14cole/20261028_GRIM/blob/5258c06/audits/claude-2026-12-01/guard-review/REPORT.md) · [Construction study](https://github.com/14cole/20261028_GRIM/blob/d633b9e/audits/claude-2026-12-01/sparse-assembly/REPORT.md)
