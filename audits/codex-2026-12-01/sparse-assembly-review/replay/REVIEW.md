# Independent replay of Claude’s sparse-assembly study

**Close the nested-skeleton candidate at the tested operating point.** Its largest mixed case missed the predeclared 20% time threshold, and its best configuration still hid two over-budget far interaction lists from the sampled gate. These results apply to the tested construction and settings. They leave other far-assembly algorithms and tolerances open.

I read the job drivers and GHOST main `394f782`, checked the operator records and rescored the raw fields at Claude commit `d633b9e`. For each field I took the largest complex difference divided by the reference peak separately in TE and TM, with no phase or magnitude fitting. All 180 complex samples were checked. The NPZs lack angle coordinates; the original drivers generate 0–358° in increasing two-degree steps. Every repetition within each solver/case has bit-identical fields. [Replay program](replay.py) · [Recalculated numbers](replay.json)

## Speed and memory

These are complete fresh-process costs in Claude's instrumented four-thread runs. Each time and RSS entry is a median of three observations per method. Both methods incur per-query instrumentation including two sparse-index lookups, deduplication of panel IDs and a lock. The sampled process-tree high-water mark checks RSS about every 20 ms. The largest mixed case falls short of a 20% saving even comparing the single fastest candidate and slowest baseline (10.77%). A restart and shared machine limit inference from timing order. There was one fixed order, shipping followed by nested, each round.

| Fixed P1 and 180 angles | Wall s, shipping → nested | Reduction | Ranges overlap | Peak MiB, shipping → nested | Logical coupling cost relative to shipping far, per query entry |
|---|---:|---:|---|---:|---:|
| Mixed, 24 GHz | 100.8 → 96.6 | 4.13% | Yes | 2,118 → 1,859 | 3.15× |
| Mixed, 12 GHz | 45.5 → 43.2 | 5.11% | Yes | 980 → 897 | 3.16× |
| Plain conductor | 84.4 → 78.4 | 7.16% | No | 1,711 → 1,630 | 2.85× |
| Two shells | 20.7 → 18.8 | 8.79% | No | 668 → 594 | 2.17× |

All archived counts by phase reproduce from the JSON receipts. At 24 GHz the median shipping far phase was 56.27 s for 41,462,244 logical entries. The candidate coupling phase was 10.30 s for 2,406,776 entries. The ratio from those denominators is **3.15×**, appreciably below the handoff's 6×. These are instrumented phase times per returned coefficient position; they include matrix algebra and other work. The shipping phase labeled far includes indexing, norms and validation, and the nested phase labeled fallback also includes final assembly work even when zero lists are rebuilt. Its entire 10 s cannot be assigned to rebuilding the six failed lists. Receipt labels need to be kept when repricing changes. Geometry support-products and exact kernel dispatches are examined independently in the companion counter study.

## Exact rows versus the released checks

Claude's exhaustive instrument fetches all exact coefficients of every far interaction list, including admissible lists stored densely. Its numerator is the largest **physical, unscaled** row sum of absolute coefficient discrepancies in that list. Its denominator is `1e-11 × operator_norm`. The same instrument accumulates physical row sums across disjoint far lists at all tree levels. I recomputed counts and maxima from individual list receipts. They retain maximum, mean and relative Frobenius statistics separately per polarization. Exact coefficient arrays and all per-row vectors are not in the archive. The whole-row maxima below come from the retained accumulator summaries.

| Geometry/configuration | Lists exceeding 1× | Largest list ratio | Largest aggregated row ratio | Scaled sampled error |
|---|---:|---:|---:|---:|
| Mixed 24, shipping | 0 / 246 | 0.186 | 0.366 | 2.12e−12 |
| Mixed 24, first nested configuration | 8 / 246 | 85.526 | 85.629 | 9.35e−12 |
| Mixed 24, stricter sampling, 47 rebuilds | 1 / 246 | 1.120 | 1.153 | 2.60e−12 |
| Mixed 24, selected nested configuration, 6 rebuilds | 2 / 246 | 17.748 | 18.099 | 3.00e−12 |
| Mixed 12, shipping / nested | 0 / 118 · 2 / 118 | 0.180 · 2.636 | 0.238 · 2.691 | 1.14e−12 · 2.22e−12 |
| Plain, shipping / nested | 0 / 249 · 0 / 249 | 0.274 · 0.274 | 0.584 · 0.618 | 2.50e−12 · 3.25e−12 |
| Shells, shipping / nested | 0 / 54 · 0 / 54 | 0.145 · 0.280 | 0.250 · 0.321 | 1.02e−12 · 2.12e−12 |

Shipping's 1e−12 local construction setting determines a **scaled list Frobenius budget** proportional to the sampled scaled norm and the square root of rows divided by columns. The release gate at 1e−11 checks full sampled rows in both original and dimensionless units, with the route-tail allowances. It does not enforce an exhaustive maximum on every individual list. Claude's exhaustive criterion extends the operator's unscaled sampled threshold to every row. The archived physical evidence establishes missed violations of that predeclared research criterion. Scaled exhaustive errors were not retained.

One level correction matters. On mixed at 24 GHz the bad lists lie one or two levels above the leaves. On mixed at 12 GHz, cluster 7 has 110 rows at level six, which **is a leaf** of the 64-leaf tree; cluster 114 has 219 rows at level five. Shipping samples 128 rows for 128 leaves at mixed 24/plain, 64 for 64 leaves at mixed 12, and 64 for 32 leaves on shells and the final Automatic mesh. Its cap is 256 MiB. An unknown location can be arbitrarily missed by a strict subset of exact rows. Neither the finite counterexamples nor the archived maximum/mean row summaries prove that every inexpensive geometry-aware detector must fail.

## Fields, fault isolation and Automatic

The maximum differences over all nine fixed-mesh comparisons per case are 5.14e−10 / 2.62e−10 on mixed at 24 GHz, 9.99e−11 / 4.33e−11 on mixed at 12 GHz, 1.83e−13 / 1.22e−13 on plain and 2.36e−11 / 2.87e−11 on the two shells. The mixed 24 GHz fixed P1 errors against the refined Dense P3 reference are 6.70e−5 TE / 6.04e−5 TM. The second Dense P3 reference differs from the first by 3.11e−7 / 3.28e−8. The independent Nyström field agrees to 2.33e−8 / 9.95e−9. That reference was generated by a direct diagnostic call: its air-side guard was 0.000625, below the prototype's 0.01 cutoff. A normal guarded Nyström publication would refuse this input. Its agreement is still an independent cross-check of these arrays.

For Automatic, both receipts give the Standard certified decision, a 3,501 → 5,247 unknown ladder, and a final third-order mesh of 1,258 panels. Candidate vs shipping is 8.5296e−7 TE / 1.8508e−6 TM; the largest differences are at 270° and 268°, respectively. Both are well under the shipping Standard mesh-change limits, and they exceed Claude’s much tighter candidate-versus-shipping 1e−8 line. The distinction matters even within the finer-digit results: against fine Dense P3, shipping has TE discrepancy **1.01495e−5** and nested **9.99783e−6**. Against Nyström those discrepancies are 1.01503e−5 and 9.99731e−6. “Both about 1e−5” is accurate; the literal “both within 1.0e−5” is not. The original Automatic receipts did not save element connectivity, per-level fields or exhaustive results. They cannot identify which operator block or construction stage causes the difference. One fresh pair of archived timing observations, 50.90 / 46.99 s, does not establish a repeatable Automatic speed advantage. The independent Automatic study in this review covers this gap.

In Claude’s fault trials we compared with the clean nested job first, isolating changes from the normal shipping-vs-nested difference. A nominal one-row 10× or 100× impulse changed TM by 7.11e−13 or 7.10e−12 while TE remained exact. The 1,000× and 10,000× cases recorded two and three injections, all missing the sampled rows; the latter changed the field by up to 1.397e−9. An all-row 10× injection hit checked rows, raised the scaled gate maximum to 8.49e−12, and passed. At 100× and above, the dimensionless gate rejected and the tile backend solved the fixture. All three tile fallback fields are identical to each other and differ from shipping's hierarchy by at most 1.65e−11. This is evidence for fallback and for the sampling blind spot on this fixture; it supplies no general upper bound on field error after a localized corruption. Precise severity and target control require deterministic locations and an independently computed field for the same mesh. The seeded term is real Gaussian and its Frobenius norm is scaled in expectation; the code does not normalize each injected sample to the nominal size exactly. The ratio uses dimensionless local construction tolerance units.

## Reproduce

With Python and NumPy, from this directory on an extracted archive:

```sh
python replay.py ../claude/audits/claude-2026-12-01/sparse-assembly replay.json
```

The raw replay spends no time reassembling the original operators. It checks their retained per-list observations against the summary and reads every timed field directly. New physical assembly, tracing and fault experiments in this review have their own receipts. The original measurements were Linux-only, four threads; Windows and physical 32 GB desktop were untested.
