# GHOST 2D independent review kit

**Recommendation** — Review the QR, correction, validation and recovery patch separately. Keep automatic weighting in research. Results below are from the implementing session on Linux. Independent review and native Windows validation of this revision are pending.

Use the [standalone patch](01-qr-correction-recovery.patch) on [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). It supersedes the patch stack for this review. Its SHA-256 is `adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c`.

The patch covers 15 files. It preserves the standard fit, existing matrix ordering, backend ranking, numerical limits and user interface. It does not include the earlier automatic weight selection, the near-limit refit heuristic or the 75% dense-selection pilot. The 204 Linux tests passed. The previous combined candidate ran three further tests specific to the excluded policies.

## Five matched checks

Every row below compares both polarizations and 361 incidences on the same mesh at fixed fitting policy. The harness checked 722 columns per row against all original dense equations. It used the dense LU result with RHS compression off as the field reference. A miss means physical or equilibrated backward error above 1e−12.

| Case | Before | Patch | Peak equilibrated error after | Peak complex field error after |
|---|---:|---:|---:|---:|
| Nested εᵣ 100, weighted | 44 | 0 | 2.86e−14 | 5.08e−12 |
| Nested εᵣ 200, weighted | 303 | 0 | 9.62e−14 | 1.65e−11 |
| Nested εᵣ 400, weighted | 348 | 0 | 4.00e−13 | 4.78e−10 |
| Large coating, 0.5 GHz, weighted, batches of 128 | 300 | 0 | 8.82e−13 | 9.6e−12 |
| Large coating, 1 GHz, forced tiles | 15 | 0 | 9.54e−15 | 9.96e−14 |

The patch eliminated **1,010 residual misses in 3,610 columns** across these comparisons. No precision limit changed. On the nested εᵣ 400 case both compressed and dense condition estimates exceeded one million. The field comparison also exceeded the tracked 1e−10 target. Strict termination was disabled only in the diagnostic driver to retain this evidence. Do not count that solve as fully accepted.

**Limits of the default fit.** Without explicit weighting, the three nested systems and the 0.5 GHz coating each still missed 722 columns. The new correction tests the retained system. It cannot recover matrix information lost during approximation. This is why the earlier combined study and the separated review patch have different standard-path results.

## Implementation and recovery

* Angular QR operates only on exactly active rows across the dense, hierarchical and tiled 2D paths. Previously inactive rows take their scale on first excitation without discarding the existing basis. An optional reservation refusal records a direct solve. Real allocation failure and cancellation still propagate.
* Compressed direct and reconstructed solutions get an equilibrated check on the retained operator, using the residual already computed for the physical check. The solver can correct a whole batch once. Compressed tiles also validate a bounded, checksummed subset of independently queried original rows, including after correction. This cannot guarantee detection on other rows.
* On a correction rejection, Automatic uses an untried, admitted dense LU backend first when available. A fresh tiled replay may follow once. A public four-angle test with a 0.78 GiB budget failed deliberately after one accepted batch. The replay agreed with dense LU to 1.33e−12 of peak. Rejected explicit compressed solves, cancellation and a second failure were exercised separately in the suite.
* On 60 synthetic diagonal cases per build with known solutions, the number of columns processed by direct factor solves fell from 30,710 to 398. The constructed cases deliberately stress structural zeros, wide batches and changing support. This is a count of extra work, not an expected speedup for a real geometry. The full-support control required 37 columns in both builds.

## Weighting experiments

The study compared ordinary weights W against additional row emphasis R, switched-off paired sampling U, local pairing L and intermediate emphasis M. Only the harness applies these substitutions. No experimental weighting strategy is part of the patch.

R squares the extra row multiplier and keeps the original column multiplier. Across nine matched comparisons R improved field agreement on six and worsened it on three. It reduced the equilibrated residual on all nine. The skewed nested system went from 1.68e−10 to about 1.96e−10 against dense LU. On the εᵣ 400 rectangle R reduced the field error to 2.3e−11, while the condition failure persisted. Disabling pairing reduced coefficient requests on the εᵣ 100 rectangle by about 18% but caused 52 failures in 144 columns.

For the fine concentric cylinder with εᵣ 400 and 768 panels per circle, R reduced failures from 72 to zero in 144 columns. The peak equilibrated residual fell from 2.84e−12 to 7.35e−14. The maximum discrepancy against the smooth cylindrical series remained about 8.29e−5 for dense LU and both weight choices. At 384 panels per circle it was 3.32e−4. Mesh refinement mattered more than the fit change for physical accuracy on these cylinders. Other shapes have same-mesh evidence only.

## Can a sample decide when to increase fitting accuracy?

A new diagnostic used the 64 independently evaluated hierarchical rows, expanded their scaled residual sum by the ratio of system to sample size, and normalized by the full retained denominator. It found the fine-cylinder failure with the original seed. Recomputing the estimate with 128 independent row selections on the fixed solution detected it only 110 times. A preventive trigger at 80% of the limit detected it 118 times. Even half the limit missed it once. On a beveled asymmetric pair the original draw flagged 36 columns, missing ten of the 30 genuinely failing columns and flagging 16 others. Those are measurements of the diagnostic, not actual solver retry counts.

A hard selector based on that estimate alone is unsafe. Further work should target the compression error in weak rows, compare with the exact operator on held-out cases, and measure the cost of any retry. No new user setting is justified.

## Cost and interpretation

Means of two runs per arm in mirrored order, one assembly worker and one BLAS thread on Linux. The clean comparison of the QR patch at fixed weighting is the first row. The other rows test research variants on the patched build. Every timed run matched its audited complex fields bit for bit. Solver time excludes the external dense audit.

| Comparison | Before, s | After, s | Before, MiB | After, MiB |
|---|---:|---:|---:|---:|
| Nested 100, original weighted → patch weighted, 361 angles | 13.02 | 12.96 | 391.4 | 391.5 |
| Nested 100, W → R, 72 angles | 11.76 | 12.19 | 337.8 | 310.0 |
| Fine cylinder, W → R, 72 angles | 11.00 | 10.77 | 321.3 | 319.0 |
| Asymmetric dielectric pair, W → U, 72 angles | 4.75 | 4.81 | 215.2 | 215.4 |

Two runs cannot establish a general speed change. The original QR timing sequence overlapped another test on the same CPU and was repeated in full on a different core. Both sequences are included. Use `accepted-timings.csv` for the table. Audit times in `comparisons.csv` include instrumentation and can overlap work on other cores. The largest full dense audit had 5,840 unknowns. No native Windows or macOS execution was performed.

The complete study contains 50 comparisons and 15,292 columns, including repeated geometries and deliberately weak configurations. All 50 passed the supplemental output checks. Only 27 met the numerical gates, and 23 also met the 1e−10 field target. Keep the physical and equilibrated limits at 1e−12 and the condition check in place. The 1e−10 field target is a useful regression metric. Do not infer physical convergence or a typical failure rate from these trials.

## Review material

Start with [HANDOFF.md](HANDOFF.md) and [REPRODUCE.md](REPRODUCE.md). The evidence ZIP includes the standalone patch, file hashes, raw field arrays, per-column errors, synthetic and recovery checks, timing records and scripts. The earlier GitHub review at 09e4b381 contains the predecessor patch stack. This kit is self-contained apart from the base repository and its runtime dependencies.
