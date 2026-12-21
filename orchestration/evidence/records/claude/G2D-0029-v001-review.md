# G2D-0029 v001 · Independent review (claude)

Disposition: **approved as a research record, with counterexamples. No release decision.**

Reviewed: evidence tree `bf8455f9c3c1191b3c95b93077433de415e40120` (94 of 94 hashes verified, scripts read before use). Main `9031e3af` unchanged.
Evidence: branch `claude/stoic-johnson-3i6k4f`, commit `992a0e69`, `audits/claude-2026-12-20/ghost-2d-g2d-0029-review/`.
Everything below was executed directly on one Linux host (4 cores, about 15 GiB) with my own driver. No CI logs were used. Product code, PRs, defaults and gates untouched.

## 1. Airfoil, 8 GHz, clean main, 22,794 unknowns

| Claim | Result |
|---|---|
| HH rejects on draw 1108550776434041670 at row 10051, scaled 1.759e-11 | Confirmed to the digit. VV passes at 4.941e-12 |
| One 356 x 1,069 rank-16 list at node 140 carries 97.69% | Confirmed (0.97687). 380,564 entries |
| Repaired HH passes the same draw at 1.872e-12 | Confirmed, plus eight further draws of mine (8.0e-13 to 1.13e-12) |
| Payload grows 5,724,224 bytes; ledger charged 6,097,608 | Confirmed. Operator bytes rise 6,107,560: the replacement plus 9,952 re-reserved index bytes. The old list is not credited back |
| Repaired and unrepaired-control fields: VV identical, HH within 3.705e-12 of peak | Confirmed with my own control draw 20261221. Control field hash equals the published one |

### Every row, not 128 samples

I fetched exact coefficients for all 22,794 rows of both operators (about 520 million entries each) and compared them with the compressed operators, by list.

| Operator | Rows over 1e-11 | Worst row | Lists responsible | Chance a 128-row draw rejects |
|---|---:|---:|---:|---:|
| HH before repair | 48 | 4.10e-11 | 1 (node 140) | 27.1% |
| VV (passed, never repaired) | 26 | 2.47e-11 | 1 (node 140) | 14.8% |
| HH after replacing node 140 | 0 | 1.99e-12 | - | 0 |

* All 48 rows lie in one leaf. The 26 VV rows are a subset. On every bad row the top list carries at least 94%.
* **Counterexample to the repair as published.** It repairs only the polarization that rejected. The repaired run solves VV on an operator with 26 rows over the limit, from the same geometric list. A proposal should treat the list in both polarizations, or revalidate the partner.
* The rejection is not rare. About 27% of draws reject this operator. The other 73% accept it with the damage present, including both control draws.
* Exact singular values of the list fall from 8.9e-6 to 7.8e-17 by the 17th. The stored rank-16 fit has relative Frobenius error 1.8e-8, about the size of the 10th to 11th value. I did not separate cross-fit error from truncation in scaled coordinates.

### Same-mesh dense LU at full size (HH)

I stored the exact HH matrix (8.3 GB), factored it in place (143 s), refined once (residual 4e-14 of the right-hand side) and injected its solutions into an otherwise identical solve to obtain dense HH fields.

| HH fields against dense LU, 361 angles | Max difference / peak | Over 1e-10 |
|---|---:|---:|
| Repaired | 2.72e-12 | 0 |
| Unrepaired control (damage present, unseen) | 5.13e-12 | 0 |
| Main without repair (tiled fallback) | 1.85e-12 | 0 |

* Applied to the exact matrix on all rows, all 361 HH solutions have normwise backward error at most 9.5e-13 (repaired) and 6.8e-13 (control).
* Solution vectors differ from dense by about 2e-6 relative while fields agree to 1e-12. Compare fields, not vectors.
* VV has no dense reference. The tiled fallback VV fields agree with the H-matrix VV fields to 3.09e-12 of peak, an independent method on the same mesh.
* So on this case the damage does not harm the fields. The benefit of the repair is cost: without it main switched to tiled compression, **502 s and 6,362 MiB against 155 s and 2,579 MiB** for my control (single runs, the repaired run itself was not timed cleanly).

### Other bodies and forced faults

* All-row censuses on the airfoil at 6 GHz (17,120) and 10 GHz (28,466) and a kite at 8 GHz (5,390, forced compression) found **zero** rows over the limit. I found no second natural rejection, so the repair is tested on one natural defect.
* Forced damage on the kite (scaled list factors, checksums re-based):

| Scenario | Outcome |
|---|---|
| One damaged list | Repaired, four draws pass, HH within 1.5e-13 of the clean run |
| Two damaged lists, different rows | One replaced, revalidation rejects, main falls back to tiled, fields correct |
| Two damaged lists sharing a row (50% each) | Repair refused, tiled fallback, fields correct |
| Entry cap too small | Refused, tiled fallback |
| Ledger too small for the replacement | MemoryError before any change; main rebuilt the hierarchical operator and passed |

No scenario published a wrong field. The repair re-bases the block checksums and layout by design, so later integrity checks cannot detect a faulty repair.

## 2. Row rule on held-out cases (two overlays, weighted fit)

Eight of my earlier bodies, draws 777 and 7, 16 requests per arm, 722 columns each, all rows against same-mesh dense LU. The condition-gate failure stays in the denominator.

| Final fit | Residual misses | Field misses | Requests clean |
|---|---:|---:|---:|
| Original weighted | 1,183 | 2,857 | 4 of 16 |
| Row rule | 1,169 | 2,943 | 4 of 16 |

* **Counterexample to generalizing the nine-request result.** On the off-axis core 900 body at 1.00 GHz, draw 777, all 361 VV columns miss the equilibrated check (2.2e-12) and the field check (6.2e-9) with or without the rule, with every gate passing.
* All residual misses here are equilibrated; physical errors stay below 1e-13.
* Retained storage rose 0.15% to 0.64% on fifteen requests and 22% on one (a case whose baseline storage itself moved 19% between draws).
* The published nine-request table was not re-run.

## Weaknesses of this review

* One host, Linux only. No Windows test. Timings are single runs, some sharing the CPU.
* One natural defect. The forced faults are synthetic uniform scalings, not real fit failures.
* Dense reference for HH only. VV rests on the census and on agreement with the tiled method.
* Near blocks and oracle error tails are included in row totals but not attributed.
* I did not test spooled partners, cancellation, checkpoints or restart with a repaired operator.
* The row-rule holdouts are my high-contrast family, which earlier reviews showed needs a tighter fit and correction trigger; they say little about ordinary bodies.

## Recommendation

1. Keep the repair as a research lead. Its case is cost avoidance, not accuracy.
2. Before any proposal: repair or revalidate the paired polarization, keep the single-repair and fail-closed behaviour, and report the row census alongside any sampled result.
3. Since about a quarter of draws reject this operator, measure the rejection and fallback rate across the 1 to 10 GHz airfoil before sizing the benefit.
4. Do not promote the row rule on current evidence.
