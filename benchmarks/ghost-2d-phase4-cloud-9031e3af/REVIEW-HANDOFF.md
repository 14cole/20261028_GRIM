# Independent check of rank estimation and P3 coating fits

Please work in disposable checkouts from 14cole/20261028_GRIM at 9031e3af37857db4cd78c330b57722d0f03885a4. Keep the current Windows QR and recovery validation independent. Run this study after the fixed-fit control is complete. No changes to production, review branches, settings or acceptance limits are needed.

Start with the reviewed 01 patch, SHA-256 adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c. The earlier Windows Phase 4 run used a different QR patch. Keep the two controls distinct. All other files here are research candidates or evidence. The two rank patches are alternatives. Check SHA256SUMS and REPRODUCE.md before testing.

## A. Rank estimation

Compare 01 against 01 plus 02-rank-pilot.patch at the same fit. Use the weighted 6 GHz airfoil with 17,060 unknowns, P1 and 20 panels per wavelength, no extra grading, 361 azimuths and both channels. Verify the unmodified case and measured ranks using independent instrumentation. The original algorithm predicts rank 119, sends all eight trial lists to a full query and stores 32 dense far lists per channel. Check memory, coefficient counts, retries and wall time in alternating matched runs. Confirm the default route and at least one asymmetric, high-contrast or near-contact input at a comparable size. Include high-rank lists where the new approach evaluates more entries. Check allocation refusal, cancellation and projection. Report all regressions.

## B. Operator approximation and field accuracy

Use 01 alone and freeze the coating potential and QR code. Reproduce the Phase 4 grid on coatHigh, its twelve mesh variants, coatSkew and coatLarge P3. Prioritize coatLarge P3 at 17,496 unknowns as the independent scaling challenge. Use fixtures/all.json or the same hashed records at 8124e8c999a16dcb70fcfab50e171e84a5d6abce. P3 means polynomial degree three. The two earlier studies shared inputs but used different QR implementations and hardware.

Compare the existing weighted fit W to the research arms D and B. Start from the same near-field multipliers in _fit_scales. Raise each normalized row multiplier to 2. Raise the column multiplier to 1.25 for D or 1.5 for B. Leave the underlying physical normalization unchanged. Use experiments.tune(hm, 'x2_1.25', {}) or experiments.tune(hm, 'x2_1.5', {}) in an isolated weighted solve before construction. Increase powers only in the approximation. Verify the reference without this hook. Probe the other loss, material and shape regimes before generalizing.

Test n5sk in particular, a 1.27 GHz skewed nested dielectric at relative permittivity 100 and nonzero loss. The fit with the smallest residual can have worse field error. Inspect the contributions of b-Hx and each interface block of (H-A)x at the worst angles. Compare to attribution.csv on the supplied coating. Check the 768-panel dielectric cylinder against a separate series reference.

## C. Decision

Use full-row original-matrix physical and equilibrated errors of 1e-12 and peak-normalized complex field error of 1e-10, per column and channel. Report magnitude, wrapped phase, null depth and mesh convergence separately. Compare total time, peak memory and commit, paired geometry calls counted once, retained operator bytes and rank. Compare with current defaults as well as W. Identify whether each change warrants rejection, further testing, or a focused product proposal. A lower peak alone cannot justify a change that introduces an accuracy failure.
