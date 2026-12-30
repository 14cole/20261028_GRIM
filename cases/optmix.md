## Material Mix selection

**A passing recipe can be evaluated and then discarded.** At `ibc/design_search.py:678–704`, the heap is cut to Keep on fixed tolerance scores if refinement is off. With refinement the pool of starts expands, then narrows at 710–712 and 766–773. The more thorough peak search at 775–791 sees only the survivors. This follows README 371–372's restriction to listed recipes, but fails the practical objective of returning the best robust recipe already evaluated.

- Use Wiener parallel, worst-case score, 8.7 GHz normal TE, PEC. Thickness 0.857 in ±35%, other tolerances zero. A has (ε,μ) = (7.25,1.26)×(1−0.0281j), B has (17.49,12.32)×(1−0.0281j). Seed 413908, refinement off.
- **Window case.** Enter equal shares, allow 0–100% each, three samples, limit −11 dB. Both runs evaluated the same three recipes. Keep 1 shows 50/50 at −8.43982 dB, +2.56 dB MISS. Keep 2 selects 100% B at −13.91586 dB, −2.92 dB PASS. Exports change accordingly from ε′=12.37 to 17.49. The interval results for the first and second scores are [−8.42920,−8.42719] and [−13.91587,−13.91386] dB. All five intentionally challenging three-recipe fixtures lose the passing winner at Keep 1. Keep 2 misses the true second place twice. Keep 3 recovers the complete order on all five, each peak within 0.065 dB. [Per-rank results](optmix_results.csv).
- **400 samples.** Initial A 45.6789%, B 54.3211%, both bounded to 10–90%. Keep 1 returns A 50.4% at −8.41478 dB. Keep 5 returns A 49.6% at −8.46102 dB. Refinement with Keep 1 returns A 50.26125% at −8.43270 dB. The already sampled A 10% was ranked 25th by the coarse calculation. Its certified worst reflection is −13.40885 dB. Changing just the objective to average correctly gives A 50.4%, mean −25.47382 dB and worst −8.41478 dB. The average winner still misses −11 dB.
- **Retaining more alone cannot fix the problem.** At −13 dB and Keep 25, the 400-sample winner A 14.4% scores −14.09419 dB PASS, yet at thickness factor 0.6635009765625002 FREDDY itself gives −12.39740 dB FAIL. Certified peak [−12.39741,−12.39540] dB. Forcing this recipe alone gives the same optimistic score. The passing 10% A alternative scores −13.41731 dB when forced. This is a separate failure to resolve the peak, even when both candidates survive. Two fresh runs matched exactly.
- **Controls.** Two independent formulations, interface summation and a transfer matrix, agreed within 1e−12 in complex amplitude. All 60 displayed ranks across five real performance metrics, TE/TM and Keep 1–3 respected ranking and bounds and matched gaps within 4.01e−9 dB or percentage points on an irregular 3×3 angle/frequency grid. All three property-target controls found the exact blend. The tests caught a copied heap-key sign change, with A 84% in place of 18%. These are targeted challenges, not field failure rates.

### Guard and use

The standalone guard first checks one realizable adverse thickness per supplied recipe, then certifies the most promising remaining recipe against those lower bounds. In a real search retain all distinct sampled and refined recipes until enough candidates have upper scores below the remaining competitors' lower scores. Use the requested metric and objective for ranking, and report the worst-case requirement separately. If the budget expires with overlap, retain the challengers as unresolved. Do not discard ties by rounded display percentage before scoring.

`proto/optmix_guard.py` is about 80 lines. On the 400 represented recipes it identified A 10% as uniquely best to numerical precision, enclosing its peak within 1.02×10⁻⁷ dB and excluding the other 399. About 0.50 CPU s on this run. It recovered all five short-list winners. Earlier coarse witnesses alone ruled out 360 alternatives at 0.002 dB precision. For the tighter result the guard localizes a feasible witness for each blend, then uses interval derivative signs to reduce monotone phase boxes to one endpoint. It abstains if the upper certificate is unavailable. Scope is one-frequency normal-incidence PEC, arithmetic two-ingredient blending, equal positive loss tangents for all properties, thickness as the only tolerance, fixed sampled pool. No continuous global or experimental claim. The 400 proposals match the observed fractions to 1.12×10⁻¹⁶, with bounds on the represented independent properties.

From the review root use the prescribed two environments and isolated Qt settings. Expectations committed in 1e174093, ad2201b5 and 6395a211. The tighter threshold was added after the initial peak miss at −11 dB.

```sh
refenv/bin/python ref/optmix.py
refenv/bin/python ref/optmix400.py
refenv/bin/python ref/optmix_pass.py
venv/bin/python proto/optmix.py
venv/bin/python proto/optmix_controls.py
venv/bin/python proto/optmix_ui.py
venv/bin/python proto/optmix400.py
venv/bin/python proto/optmix_pass.py
refenv/bin/python proto/optmix_guard.py
```

The three-recipe comparison records every evaluated share and rank. The Qt replay sets widget variables, lets the actual worker finish, and reads the exported CSV. The 400-sample replay checks all unrefined proposal fractions, then contrasts refinement and averaging. A zero-reflection limit in an unused air-backed control may warn while generating the short PEC fixtures.
