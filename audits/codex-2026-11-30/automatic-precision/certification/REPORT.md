# What Automatic certifies at a tighter tolerance

**Automatic certifies a measured change between two discretizations.** After both linear solutions pass their numerical requirements it publishes the finer result if every requested mesh comparison passes. The reported estimate of the remaining spatial error does not affect this decision. The distinction affects a proposed 0.1% or 0.01% field-accuracy target even when the requested policy is carried through every code path.

## The exact limits and mesh routes

The following limits apply at production commit `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. All four rows use a 1.5 default refinement factor and 0.03 dB/phase amplitude-floor fractions. Fractions in the complex columns are relative to field amplitude.

| Mesh policy | Complex RMS / max | Smoothed magnitude RMS / max (dB) | Phase RMS / max (degrees) |
|---|---|---|---|
| Named Standard | 0.02 / 0.05 | 1 / 3 | 5 / 15 |
| Named Tight | 0.005 / 0.01 | 0.25 / 0.75 | 2 / 5 |
| Research 1e−3 | 0.0005 / 0.001 | 0.02 / 0.1 | 0.2 / 1 |
| Research 1e−4 | 0.00005 / 0.0001 | 0.002 / 0.01 | 0.02 / 0.1 |

The research 1e−4 setting has the same six numerical tolerances as Claude’s `TIGHT_POLICY`. Named Tight is 1% maximum change on the global reference route. Named Standard is 5%. An external study may separately **score** a Standard output against a 0.1% field-error target. A score outside that target does not itself violate the Standard policy.

1. Small jobs with fewer than 512 predicted linear reference panels can go directly to a P1 pair. Automatic also keeps the linear path for explicitly fixed counts throughout, certain material models, or when per-primitive coarsening leaves too many cubic degrees of freedom. For the P1 route a single base/finer pair is compared using the caller’s full policy. A failed final comparison raises an exception. Realized panel growth can differ from the requested factor due to per-primitive counts and existing geometric refinement. (`tools/GHOST/ghost_backend/twod/adaptive_geometry.py`, lines 99–134, `twod/adaptivity.py`, lines 118–156, `twod/solver.py`, lines 4028–4069.)
2. When the higher-order search runs, P2 and P3 solve on the same coarsened mesh. Its acceptance ceilings are 0.001/0.002 complex RMS/max, 0.05/0.25 dB and 0.5°/2°. Each ceiling is applied with `min(requested, ceiling)`. A failed pair can lead to up to two further cubic comparisons on successively finer meshes, with extra refinement on marked primitives. An aggressive initial coarsening of eight can retry at four. Eligible failures can fall back to the global P1 pair under the **original requested policy**, including its phase and dB requirements. (`twod/adaptivity.py`, lines 157–165 and 263–353.)
3. The solver requires qualified panel quadrature and applicable surface-wave sampling on both discretizations. The solve requests strict numerical quality including residual and conditioning checks. For certification a genuine panel-count increase or eligible polynomial enrichment is required. TE and TM are each certified, so a smaller-amplitude channel cannot be hidden by pooling it with the stronger channel. (`twod/solver.py`, lines 4028–4045, 4072–4084 and 4097–4165.)
4. The complex metric divides the magnitude of each angle’s complex-field difference by the larger peak of the two meshes, separately for each frequency and polarization. The maximum covers all supplied samples. RMS aggregates the normalized samples within each channel. The dB metric adds 0.03 times the per-frequency peak to both magnitudes before taking logs. The phase metric uses wrapped phase differences where both amplitudes exceed 0.03 times peak. Angular interpolation, errors in the geometric drawing, and pointwise relative accuracy at a deep null are outside this check. (`runs/quality.py`, lines 337–386, 518–587, `twod/solver.py`, lines 4159–4172.)

## Checks with a known answer

We executed the production comparator on controlled complex fields at 180 monostatic directions over a full revolution. Two channels had amplitude scales 1 and 0.03. A field sequence had the form `F_h = (1 + b + C h^p) F`, where `F` was known and the refinement factor was 1.5. The pair differences, true fine-field error, and all individual pass/fail decisions are in `policy-results.json`. These constructed sequences test the acceptance rule, separately from the physical solver comparisons in sibling studies.

| 1e−4 policy, last of two passing comparisons | Measured max change | Reported error assuming p=1 | Known fine-field error |
|---|---:|---:|---:|
| First-order convergence, no common bias | 4.50e−5 | 9.00e−5 | 9.00e−5 |
| Order 0.25, no common bias | 4.50e−5 | 9.00e−5 | 4.22e−4 |
| First-order convergence, 3% common bias | 4.37e−5 | 8.74e−5 | 3.009% |

Both adjacent comparisons passed all six limits even in the last two cases. At `1e−3` the slow-convergence case had known error `4.22e−3`. The 3% common bias illustrates how two or more levels can share a systematic error. It is a mathematical control, not an observation of a 3% common bias in shipping GHOST. A separate single-angle perturbation in the weaker channel correctly failed that channel by a factor of three. The same change divided by the stronger channel’s peak would pass. A 180° phase flip at one artificially deep null passed the phase mask and appeared in the complex metric as designed.

For a genuinely asymptotic single error term with refinement ratio `r` and actual exponent `p`, the remaining fine error is proportional to `delta/(r**p−1)`. Production uses `p=1` and the **realized** panel ratio on h changes, or the node ratio on a same-panel polynomial enrichment. It calculates the estimate for the report after evaluating the mesh gate. An unknown convergence exponent, nonuniform refinement and changes of basis all limit what this approximation establishes. (`runs/quality.py`, lines 37–73, `twod/solver.py`, lines 4187–4205.)

A separate test drove the real hp controller and global reference pair with synthetic low-level solves and an eligible geometry stub. All four policies produced a P2, P3, P3, P3, P1, P1 sequence. A 0.2991% complex change rejected the coarsened candidates. The final P1 pair passed named Standard and Tight, while `1e−3` and `1e−4` rejected the job. The two custom policies survived fallback intact. Changing only the hard-coded hp ceilings in a future implementation would leave the named-policy fallback looser. This control-flow test uses synthetic amplitudes and has no solver performance interpretation. See `fallback-results.json`.

## Implications for a supported precise target

- Describe the current result as a **mesh-change certificate**. Define any proposed field-accuracy target using the complex amplitude, both channels, the angular grid and the supplied geometry. Treat the algebraic, integration, conditioning and sampling checks as prerequisites. Pass the full policy unchanged to every fallback.
- On small jobs, test a same-panel P2 check after P1 and a materially finer or differently distributed h check where the independent comparisons disagree. A low-cost h estimate can flag cases for that work. On an order-enriched mesh the confirmation should also change the spatial partition around singular corners, close surfaces or junctions when appropriate. Run the candidate strategy on held-out families and charge its refusals, fallback work, time and memory. A numerical target calibrated in this way is an empirical accuracy claim with a stated domain. A rigorous guarantee requires an independently justified field-error bound for each family or solve.
- A precise sufficient test can be written if a trustworthy reference bound is available. Let `C` be a check field known to satisfy `||C−F||∞ ≤ ε ||F||∞` with exact field `F`. If `||U−C||∞ ≤ δ ||C||∞`, then `||U−F||∞ / ||F||∞ ≤ ε + δ(1+ε)`. For a grading rule that promises to match or improve the ungraded result, use a common absolute reference uncertainty `u` per channel. If the measured gap in distance to the check field between ungraded and graded exceeds `2u` in favor of grading, the true error ordering follows. Refinement differences supply empirical uncertainties unless separately bounded. Running and returning the ordinary solution on ambiguity protects its existing outcome, with a possible increase in job time.

## Reproduce

Set `CHECKOUT` to the production repository at the commit above. Run the following commands from this directory. Outputs include the raw complex synthetic sequences, native comparator measurements, controller trace and assertions. No physical solver rerun is needed for these two control tests.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check_policy.py "$CHECKOUT" --out replay
python check_fallback.py "$CHECKOUT" --out replay
cmp policy-results.json replay/policy-results.json
cmp fallback-results.json replay/fallback-results.json
```
