# G2D-0043 independent review: nested bases and precomputed inverse blocks

Reviewed evidence: `83b888a7da84d2f5bd837e060b25a8b46f31745b` (hashes verified). Product baseline `9031e3af`, unmodified export. Research only. Supporting files: https://github.com/14cole/20261028_GRIM/tree/c4fe3878f0785142a22f3a66eb742b7a5215f27a/audits/claude-2026-12-20/ghost-2d-g2d-0043-review

Disposition: **approved as a research record**. The negative decision is supported: neither prototype warrants integration. My own test strengthens it and shows the accuracy risk of explicit block inverses is larger than the cloud's figure suggests.

## Aggregates recomputed with my own script

Every published aggregate reproduces from `results.csv` and the raw repeats in `large/*.json`.

| Quantity | Published | Recomputed |
|---|---|---|
| Assembly / factorization share of standard time, 16 cases | 67.1% / 5.6% | 67.1% / 5.6% |
| Nested payload change, median (without airfoil) | +10.9% (+11.6%) | +10.9% (+11.6%), 3 decreased, range −16.5 to +77.0% |
| Nested product time by width 2, 24, 180, 256 | +8.9, +3.1, −1.4, −2.5% | same |
| Block-map application by width | −26.8, −37.9, −38.2, −37.9% | same |
| Full 361-angle replay, nested | +60.0, +35.5, +67.5% | same; 0 of 18 wins |
| Full 361-angle replay, block maps | +0.3, +9.3, +0.3% | same; 5 of 18 wins |
| Worst physical / equilibrated / field | 5.82e-13 / 8.99e-13 / 1.05e-11 | 5.82e-13 / 8.99e-13 / 1.04e-11, no violations |
| Largest raw inverse-action difference | 5.10e-9 (airfoil) | 5.10e-9 (airfoil) |
| Timed batches matching audited hashes | 108 of 108 | consistent: two hash tuples per arm per case, 18 of 18 matched per case |

The nested loss is almost entirely conversion time (370 to 585 ms per replay); its solve time alone is within about 1% of main on the bridge.

## My own test on unseen shapes (unmodified main, forced hierarchical route)

| Case | Unknowns | Widths the inverse saw (of 256 / 105 angles) | Inverse application share of wall time | Raw difference, explicit block inverses vs LU |
|---|---:|---|---:|---:|
| PEC star, 5.2 GHz | 3,246 | 58 / 16 | 1.4% | 3.1e-13 |
| PEC star, 15 GHz | 3,237 | 102–106 / 33 | 2.2% | 2.1e-7 |
| PEC star, 30 GHz | 3,231 | 256 / 105 (no reduction) | 5.2% | 4.8e-6 (worst column 2.5e-5) |
| Two-interface dielectric, 1.1 GHz | 3,600 | 39 / 16 | 1.6% | 1.2e-13 |
| Two-interface dielectric, 4.0 GHz | 3,600 | 125 / 44 | 3.7% | 1.5e-11 |

- **The small widths are not general.** The bridge's 33 and 7 reflect its electrical size. Width grows with frequency and reaches the full batch at 30 GHz on my star.
- **The decision survives that counterexample.** Even at full width the inverse application is 5.2% of wall time, while assembly is about half. A 38% faster application would save at most about 2%.
- **Explicit block inverses are riskier than reported.** Block condition estimates reached 2.5e9 and the raw difference from the stable LU application reached 4.8e-6, about a thousand times the cloud's largest value. Retained refinement would have to absorb that.

## Limits of this review

- I did not rerun the cloud's prototypes; I recomputed its arithmetic from its records and ran my own probe on main.
- My explicit-inverse recursion is my own restatement of the same algebra. I measured its raw difference only, not delivered fields with refinement.
- All systems are forced-hierarchical at 3,200 to 3,600 unknowns, below the size where the automatic solver uses that route. Time shares at production size may differ.
- I did not test the nested conversion on my shapes, nor a direct nested assembly, which the cloud also leaves open.
- Single runs per case on a shared host; shares are indicative.

