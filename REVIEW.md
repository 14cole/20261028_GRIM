# Independent checks for a later round

This is a standalone evidence package. There is no current assignment. Preserve the existing review pins for G2D-0015 and G2D-0016, pending pull requests, desktop jobs and benchmark branches. No solver change is proposed for integration by this publication.

## First priority · adjacent-panel assembly

- Apply only [touching.patch](touching.patch) to the pinned solver and inspect the old and new Cartesian expressions. Compare direct and tabulated kernels, near-coincident corners just above and below the rounding rule, translated coordinates, nearly parallel panels, both normals and graded corners. Look for changes on other native math libraries.
- Reproduce the isolated unit checks and matched end-to-end pairs. Check each output against its **same-thread** control. Include Windows and large asymmetric monostatic examples with independent choices of panel counts, materials and electrical sizes. Check time in touching assembly and the full solve separately. Measure peak process memory and temporary allocation pressure. Time a largely unaffected higher-order solve as a negative control.
- Reproduce the existing coated-body residual failures before assigning any cause to the patch. Check whether they are dominated by the operator or retained solve. The candidate leaves the observed failures unchanged.

## Second priority · high contrast

- Use the correction overlay and weighted compression exactly as pinned. Verify seed 7 on 736 panels per interface, then independent new seeds. The sampling-only failure and the narrowest margin of the stricter rule are more informative than a count of successful outputs.
- Inspect the interaction between pilot rank, the direct-SVD shortcut and retained dense lists. Check if the same accuracy is possible with lower peak rank by changing the pilot without weakening an error budget. Compare against blanket tightening and include unconditional weighted controls. Treat the contrast screen of eight as unvalidated.
- Look for failures with more than two nested interfaces, mixed electric and magnetic contrast, other polynomial orders, other loss regimes, different frequencies and a large system. Check against the same-mesh dense matrix where feasible. Locate zeros independently and quantify their displacement with mesh refinement.
- Keep the physical and equilibrated residual audits, complex field comparison, reciprocity and passive energy checks. Treat the angular criteria as research only. Do not derive an automatic or user-facing accuracy policy from this study.
