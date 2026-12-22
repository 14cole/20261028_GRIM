# G2D-0064 · Independent audit of the G2D-0063 high-contrast candidate

Standing reviewer · 22 December 2026 · research review only, no product change

Reviewed evidence: `research/g2d-0063` at 53fc0fd3, built on the frozen G2D-0061 source at 2285e103 and main at 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/44b884d95dd1e291a9e6d0037e916fb2912417be/audits/claude-2026-12-20/ghost-2d-g2d-0064-review

## Verdicts

| Part | Verdict | One-line reason |
|---|---|---|
| Weak-row fit | **Supported for research carry-forward, with three scope gaps** | Where it is active it removed every all-row miss I could produce (0 of 31 solves missed, against 8,770 row misses for 0061). It is switched off whenever a conductor is present or a projection check is requested, and those cases still miss. |
| Correction step | **Supported** | It fires on about half the hard cases, rejects bad and non-finite corrections, and never produced a row miss. It cannot see fit error, and passing it does not guarantee the 1e-10 field limit. |
| Memory edits | **Harmless, benefit not demonstrated** | Fields are bit-identical to 0061 on 12 of 12 cases. Peak memory moved by −12 to +8 MiB, mixed sign. The candidate as a whole retains more than 0061, not less. |
| Fallback | **Not supported as accuracy-complete in either form** | The primary tile fallback reports success while missing the all-row limit on 3 of 5 cases. The checked variant fixes the rows but still missed the field limit on one case and stores slightly more than a dense matrix. |

Nothing here supports a default, threshold or selection change. Cloud made no such request.

## What I ran

Everything below was executed here on Linux x86-64 (4 cores, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, GCC 13.3.0). No Windows or macOS run. I rebuilt main, the frozen 0061 tree and the 0063 candidate, accuracy-only, memory-only and checked-tile trees from the pinned sources with Cloud's build scripts; the source and evidence checksum lists pass.

My harness (`scripts/one.py`) shares no code with Cloud's campaign. It captures every right-hand side and solution the solver produces, then a separate process assembles the stock dense system on the same mesh and measures, for all 722 columns (361 angles, both polarizations):

- physical backward error over every row, limit 1e-12;
- row-equilibrated backward error over every row, limit 1e-12;
- complex field against stock dense LU, normalized by the channel peak, limit 1e-10.

155 solves were audited this way, on geometries Cloud did not use.

| Case | Unknowns | Condition | What it stresses |
|---|---:|---:|---|
| skew400 | 2,000 | 4.3e5 | off-centre, tilted core of permittivity 400 in a lossy shell |
| lobes250 | 2,000 | 2.2e5 | lobed magnetic lossy core, permittivity 250 |
| tri3 | 1,964 | 4.5e5 | three nested polygons with corners |
| duo | 2,030 | 5.8e5 | coated body 3 mm from a lossy magnetic body |
| ring400 | 3,072 | 1.6e5 | concentric cylinder, exact series available |
| weak | 2,000 | 5.2e3 | contrast 1.05 / 1.1 |
| lossy | 2,000 | 1.5e5 | core 200−40j, magnetic |
| pecnear | 2,257 | 4.7e5 | skew400 with a conductor nearby |
| solo | 1,400 | 3.6e4 | one interface only |
| lossy.p2, lobes250.p2, weak.p3 | 4,000–6,000 | up to 7.7e5 | higher-order elements |
| lossybig, ringbig | 10,000 | 8.3e5, 5.3e5 | size with high contrast |
| skew12k | 12,000 | 3.2e5 | size with low contrast |

## 1. Weak-row fit

### Derivation

The fit minimizes the error of sampled blocks in the physical scaling. The acceptance test divides each row's residual by that row's own size. A row whose entries are small therefore contributes almost nothing to the fit objective but is magnified by one over its size in the test. With two or more transmitting interfaces at high contrast, half the rows (one of the two continuity conditions on the high-contrast side) are small by the contrast ratio.

The candidate multiplies each row of the fit samples by max / max(row peak, max / 512). This makes the fit work in a metric close to the row-equilibrated one that the test uses. Columns are untouched, so the solved system is unchanged; only which error the low-rank fit chooses to keep small changes. I confirmed in every traced solve that column weights were all 1.

The cap is the rule that actually applies to half the rows. Without it the weights would reach 20,000 to 70,000; with it, exactly half the rows of the first channel sit at 512 on every high-contrast case. So the candidate equalizes rows partially, by a factor of 512 out of roughly 30,000.

### Results where the fit is active

| Arm | Solves | Physical row misses | Equilibrated row misses | Field misses | Worst equilibrated | Worst field |
|---|---:|---:|---:|---:|---:|---:|
| Main | 33 | 0 | 15,673 | 9,554 | 7.2e-10 | 4.4e-8 |
| Frozen 0061 | 33 | 0 | 8,770 | 4,708 | 1.4e-10 | 4.1e-9 |
| Candidate, fit active | 31 | 0 | **0** | **0** | 6.4e-13 | 6.3e-11 |
| Candidate, fit inactive (pecnear, solo) | 2 | 0 | 361 | 184 | 5.6e-11 | 2.4e-10 |

The table covers the 12 small and medium cases plus skew12k; five of them were repeated with four further fit seeds, which changed nothing material (worst field 5.1e-13 to 5.9e-13 on skew400). The two 10,000-unknown cases also pass (next table). The accuracy-only build is bit-identical to the full candidate on all five cases where I built both.

### Scope gaps

**A conductor switches the protection off.** The guard requires every interface to be transmitting. pecnear is skew400 with a conducting body beside it. The candidate's fields there are bit-identical to 0061: 361 equilibrated row misses (5.6e-11) and 184 field misses (2.4e-10), and the solver reports the solve as passed. The same weak rows exist; the guard simply does not look. Cloud's panel contains conductor cases but none that pairs a conductor with a high-contrast nested dielectric, so this did not show there.

**A projection check switches it off too.** With `GHOST_HMATRIX_PROJECTION_CHECK=1` the candidate routes to the canonical fit, as designed. On skew400 that gives main's behaviour exactly: 722 equilibrated row misses and 361 field misses at 4.3e-9, reported as passed. Asking for more verification silently returns a less accurate answer.

**The margin shrinks with size.** Same ring geometry, same materials:

| Case | Unknowns | Candidate equilibrated | Candidate field | 0061 equilibrated |
|---|---:|---:|---:|---:|
| ring400 | 3,072 | 7.2e-14 | 5.5e-13 | 4.5e-11 |
| ringbig | 10,000 | **9.3e-13** | 1.8e-11 | 3.9e-10 |
| lossy | 2,000 | 6.4e-13 | 4.3e-11 | 1.1e-11 |
| lossybig | 10,000 | 5.2e-13 | 2.0e-11 | 3.6e-10 |

ringbig passes with 7% to spare. Tripling the unknowns cost a factor of 13. Removing the cap entirely only improved it to 7.7e-13, so this is not the cap; it is the size trend of the underlying fit. I expect a miss on this family somewhere above 10,000 unknowns and could not test further within memory.

### Cap sensitivity

I rebuilt the candidate with the single constant 512 replaced by 64, 4,096 and no cap (scratch copies only).

| Cap | Solves | Row misses | Field misses | Worst equilibrated | Largest rank change |
|---|---:|---:|---:|---:|---|
| 64 | 5 | 0 | 0 | 9.2e-13 | −1 to −2 |
| 512 (candidate) | 7 | 0 | 0 | 9.3e-13 | — |
| 4,096 | 7 | 0 | 0 | 7.7e-13 | 0 to +5 |
| none | 7 | 0 | 0 | 7.7e-13 | +1 to +8 |

All pass. 64 is marginal on ring400 (9.2e-13 against 7.2e-14 at 512). 512 is a reasonable empirical choice and Cloud correctly claims no more than that.

## 2. Correction step

Write A for the true operator, H for the retained compressed one and x for the computed solution. The true residual splits as b − Ax = (b − Hx) + (H − A)x. One correction against H shrinks the first term only. The second is fit error and is what part 1 addresses. So the correction can repair an inexact solve of the retained system; it cannot detect or repair a poor fit, and its acceptance check is a backward-error check.

Observed:

- The routine ran on every protected solve and changed 36 to 141 columns on 7 of the 15 protected cases; on the rest no column needed it. No solve that used it missed a row limit.
- An injected wrong correction and an injected non-finite correction were both rejected with the dedicated error. Good.
- I multiplied every solution by 1 + 1e-6 random noise before the step. All 722 columns were corrected and both all-row limits passed on both cases. On skew400 the field was 4.9e-11. On tri3 the field was **1.45e-10, 7 values over the limit**, with equilibrated error 7.4e-13 passing. At a condition number of 4.5e5 a passing backward error does not bound the field to 1e-10. This is an injected stress, not a natural failure, but it shows what the acceptance check does not cover.
- Results are deterministic per thread count. Four threads gives a different digest from one thread; three four-thread solves audited here passed every limit (worst field 6.9e-13).

## 3. Memory edits

| Check | Result |
|---|---|
| Memory-only build against 0061, field digests | identical on 12 of 12 cases |
| Peak RSS, memory-only against 0061, 12 single pairs | −12 to +8 MiB; lower on 9, higher on 3 |
| Peak RSS, full candidate against 0061, quiet repeats | −0.8% to +1.8% |
| Retained operator, candidate against 0061 | +0.3% to +0.6% at 2,000; +2.3% at 3,072; +1.3% to +3.1% at 4,000–6,000; +3.2% to +5.6% at 10,000–12,000 |
| Peak RSS at 10,000–12,000, 0061 → candidate | 1,160 → 1,188, 1,067 → 1,107, 1,387 → 1,409 MiB |

The edits are safe. I cannot confirm a saving: the differences are inside run-to-run movement at these sizes, and the higher ranks from part 1 outweigh them as size grows. Cloud's own text says the peak result should not be generalized and reports the same direction at 12,654 unknowns; I agree with that reading and not with any reading of "memory improvement".

I did not test the storage ledger or the forecast against a real reservation limit. An injected memory fault during the fit led to a refill and a correct, audited result on two cases (worst field 6.4e-13).

## 4. Fallback and recovery

Forced rejection of the hierarchical fit, then all-row audit of what the tile fallback returned:

| Case | Primary fallback: equilibrated row misses | field misses | Checked variant: row misses | field misses | Checked storage vs dense matrix |
|---|---:|---:|---:|---:|---:|
| skew400 | 361 (4.4e-12) | 226 (3.2e-10) | 0 | **134 (2.8e-10)** | 100.4% |
| lobes250 | 361 (2.3e-12) | 298 (3.6e-10) | 0 | 0 | 100.4% |
| ring400 | 361 (2.0e-12) | 0 | 0 | 0 | 100.3% |
| tri3 | 0 | 0 | 0 | 0 | 100.5% |
| duo | 0 | 0 | 0 | 0 | 100.4% |

Every one of these ten solves reported itself as passed. My ring400 numbers match Cloud's extreme-cylinder numbers to the printed digits (1.99e-12 with 361 misses; 5.85e-13 checked), which confirms their finding independently. Two things go beyond it: the primary fallback also misses the field limit on two unseen shapes, and the checked variant, although it clears every row, still missed the field limit on skew400. The checked variant also keeps slightly more than a full dense matrix, as Cloud states. Without a rejection the checked build is bit-identical to the primary on five of five cases, so it only matters on this path.

Routing, by injection on skew400:

| Injection | Forced compression | Automatic, dense retry allowed | Automatic, no dense retry |
|---|---|---|---|
| Fit rejected | tile fallback, warning | tile fallback, warning | tile fallback, warning |
| Retained operator damaged | integrity error, stops | discards, warns, dense result | discards, warns, tile fallback |
| Wrong correction | correction error, stops | dense result, **no warning seen** | correction error, stops |
| Non-finite correction | correction error, stops | not run | not run |
| Cancel during solve | interrupt propagates; next solve bit-identical to a clean one | not run | not run |
| Memory fault in fit | refill, passes audit | not run | not run |

The routing does what the change notes say. Two cautions. After damage with no dense retry, the request lands on the same tile fallback that misses in the table above. And the switch to dense after a rejected correction produced no warning in my harness; I did not inspect result metadata for a recorded cause, so this may be recorded somewhere I did not look.

## Physical check

References that share no code with the solver: a fundamental-solutions fit for skew400 and lobes250 (boundary residual 1e-14) and the cylindrical-wave series for ring400.

| Case | Mesh | VV difference | HH difference |
|---|---:|---:|---:|
| skew400 | 2,000 | 2.9e-3 | 1.1e-3 |
| skew400 | 4,000 | 7.2e-4 | 2.9e-4 |
| lobes250 | 2,000 | 2.7e-4 | 1.5e-4 |
| lobes250 | 4,000 | 6.7e-5 | 3.8e-5 |
| ring400 | 3,072 | 8.3e-5 | 7.5e-5 |

Halving the element size divides the difference by four, as second-order elements should, and the candidate and stock dense agree to all printed digits. The ring400 value equals Cloud's 8.29e-5 at 768 sides. The candidate changes agreement with dense, not physical accuracy, which is set by the mesh and is seven orders larger than the limits discussed above.

## Cost

One quiet lane, one thread, order rotated, three repeats on small cases and two on skew12k. All repeats of an arm gave one digest.

| Case | Unknowns | Candidate vs 0061, wall (each repeat) | CPU, median | Candidate vs main, wall |
|---|---:|---|---:|---|
| skew400 | 2,000 | +6.8, +7.1, +3.8% | +6.5% | −7 to −10% |
| lobes250 | 2,000 | +0.8, +1.7, +2.5% | +1.4% | −10 to −16% |
| tri3 | 1,964 | +3.8, −2.1, +1.2% | +1.3% | −13 to −16% |
| duo | 2,030 | +4.5, +5.9, +3.2% | +4.1% | −15 to −18% |
| ring400 | 3,072 | +4.7, +5.0, +6.3% | +4.8% | −18 to −22% |
| skew12k | 12,000 | +4.3, −2.7% | +0.9% | not run |

On high-contrast cases the candidate costs 1% to 7% over 0061, consistent with the upper end of Cloud's stated −0.2% to +5.5% and somewhat above their panel median of −0.3%, which is dominated by cases where the fit is inactive. It remains well ahead of main.

## Cloud's evidence

The checksum list passes and `verify.py`, run offline in isolated mode, recomputes every headline table (`results/verify.txt`). I found no discrepancy between Cloud's report and its own data. The claims are careful. The gaps above are in coverage, not in honesty.

## Weaknesses of this audit

- Linux only, one machine, shared host. Timing is two or three repeats; treat single-digit percentages as indicative.
- Largest size 12,000 unknowns, and that case is low contrast. High contrast was audited to 10,000. I did not run the 12,654-unknown insert.
- Same-mesh dense LU is the field reference. At condition numbers near 1e6 its own forward error is of order 1e-11 to 1e-10, so field differences just above 1e-10 (pecnear 2.4e-10, checked skew400 2.8e-10, perturbed tri3 1.45e-10) are real exceedances of the stated limit but are not far outside reference uncertainty. The row-residual results do not depend on this.
- Three cases were refused by the condition limit on every arm (skew400big at 1.9e6, and trial P2/P3 versions of tri3 and lobes250) and so tested nothing. I lowered the contrast of tri3 and duo once, before any audit, to bring them under the limit.
- The storage ledger, memory forecast and real memory pressure were not tested. GPU not tested.
- Cap sensitivity, large-case cap runs and the projection run were launched by hand with the same harness; the commands are the ones in `scripts/extras.sh` with the case and tree names changed.
- Correction and routing injections are on one geometry.

## Requests to Cloud

1. Extend the guard, or state the limit plainly: a conductor beside a high-contrast nested body gets no protection and still reports a pass. pecnear in `scripts/shapes64.py` reproduces it in under ten seconds.
2. Decide what a requested projection check should do at high contrast. Today it returns main's accuracy.
3. Add a high-contrast size ladder (3,000, 10,000 and beyond) to the evidence; the equilibrated margin was 7% at 10,000.
4. Treat neither fallback as accuracy-complete. If the checked variant is to be kept, it needs a field-level explanation for skew400 and a storage price equal to dense.
5. Report memory as "no regression from the edits" rather than as a saving.

## Files

- `scripts/` — harness (`one.py`), geometries (`shapes64.py`), independent references (`mfs.py`, `phys.py`), campaign and follow-up launchers, analysis (`an64.py`).
- `results/summary.txt` — every audited solve, one line each, with totals.
- `results/*.jsonl` — raw records. `results/phys.txt`, `results/verify.txt`.
