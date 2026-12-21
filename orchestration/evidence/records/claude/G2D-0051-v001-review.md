# G2D-0051 · Independent review of the closed-form radial integration at shared panel endpoints

**Disposition: approved as research.** The mathematics is right, the prototype is at least as accurate as the stock rule on every eligible pair I tested, it falls back bit for bit whenever it should, and on my own shapes it changes fields only at rounding level while cutting assembly time by a quarter to a third. This is not an approval to integrate: the prototype is an in-process substitution with a locally built library, and native Windows behaviour is untested.

Reviewed evidence: prototype 62f2efad (kernel `moments.c` and adapter `radial.py`, hashes confirmed against the commit), evidence at 70192d4c, solver main 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/61c81d1d5313e2db16c7a679032b279a964edb87/audits/claude-2026-12-20/ghost-2d-g2d-0051-review

## Derivation

I re-derived the series from the small-argument expansion of the outgoing Green function and the term-by-term radial moments for the single-layer kernel and its normal derivative. Both formulas in the method note are correct, and the code implements them as written: constants, harmonic-number recurrence, coefficient recurrence, the two Duffy triangles, the basis mapping for all four endpoint orientations, and the sign of the observation-side derivative. The truncation (6, 9 or 13 terms by electrical length) leaves a tail far below rounding at the stated limits.

## Kernel against independent integration

My reference shares no code with either implementation: my own Duffy split, a composite angular rule graded toward the near-singular point, a radial substitution with 64 Gauss points, SciPy Hankel functions. 1,600 random directed pairs, of which 1,007 were eligible for the new routine. Errors are the largest entry difference divided by the block's peak.

| Set | Pairs (eligible) | Single layer: new / stock | Normal derivative: new / stock |
|---|---|---|---|
| Generic: 20–180°, length ratio 0.2–5, real and lossy | 400 (321) | 1.6e-14 / 9.1e-15 | 1.0e-12 / 1.0e-12 |
| Uneven lengths, ratio 0.01–100 | 200 (61) | 1.3e-14 / 3.5e-15 | 4.2e-13 / 4.2e-13 |
| Small angles, 1–40° | 200 (29) | 1.3e-14 / 4.6e-15 | 8.4e-13 / 8.4e-13 |
| Nearly straight, 179.9–180° | 100 (100) | 1.2e-14 / 8.9e-16 | 4.1e-13 / 4.3e-13 |
| At each series switch (0.125, 0.5, 1.5), within 1e-9 | 180 (114) | 1.2e-14 / 7.4e-15 | 6.4e-13 / 6.4e-13 |
| Above the 1.5 limit | 40 (0) | identical to stock | identical to stock |
| Electrical length 1e-12 to 1e-6 | 60 (47) | 1.3e-14 / 1.8e-15 | 7.1e-13 / 7.1e-13 |
| Almost purely lossy wavenumber | 100 (76) | 1.2e-14 / 2.4e-15 | 2.8e-13 / 2.8e-13 |
| Heavy loss | 100 (81) | 1.3e-14 / 6.0e-15 | 4.0e-13 / 4.0e-13 |
| Micrometre panels; kilometre panels | 120 (97) | 1.2e-14 / 1.7e-15 | 4.4e-13 / 4.4e-13 |
| 10 km from the origin | 100 (81) | 1.2e-14 / 4.5e-15 | 4.2e-13 / 4.2e-13 |

- **No eligible pair was materially worse than stock.** The normal-derivative error is the same for both because it comes from the shared 20-point angular rule, as the method note says. One generic pair exceeds 1e-12 on both implementations equally (1.02e-12).
- **The single-layer figures near 1.2e-14 are the floor of my double-precision reference, not an error in the new routine.** Against 40-digit radial integration at the same angular nodes (mpmath, three eligible pairs) the new routine is within 8.6e-16 and stock within 1.1e-14. The closed form is the more accurate of the two radially.
- **Ineligible pairs reproduce stock bit for bit:** every acute or strongly uneven pair (graded path), every pair over the limit, 30 pairs with a wavenumber in the wrong half-plane, and 30 pairs whose corners agree only to rounding.
- Nearly straight pairs show a 4e-13 difference between the two implementations on the derivative block. That block tends to zero for collinear panels, so the relative figure is inflated; both sit equally far from the reference.

## Full solves on my own shapes

Twelve shapes fixed before timing, none from Cloud's panel: a sharp eight-point star, mixed dielectric polygons with an impedance sheet, a smooth offset two-layer body, a coated magnetic body, a lossy magnetic body whose neighbouring panels differ in length by up to about 8:1, a conductor with 1,000 teeth, and two coarse meshes placed at the eligibility limit (one with the interior over the limit and the exterior under it). One frequency, 361 angles, both polarizations, one thread. Every delivered solution column was multiplied by the unmodified dense operator with direct right-hand sides.

| Shape | Unknowns | Backend | Eligible / stock-routed pairs | Field change vs stock | Field vs dense: stock / new | Equilibrated: stock / new |
|---|---|---|---|---|---|---|
| Star | 919 | dense | 1,838 / 0 | 1.3e-14 | 1.3e-14 / 1.3e-14 | 7.9e-16 / 7.8e-16 |
| Mixed | 1,226 | dense | 3,214 / 0 | 7.0e-15 | 5.0e-15 / 7.9e-15 | 3.7e-16 / 3.6e-16 |
| Two-layer | 2,000 | dense | 4,000 / 0 | 3.9e-13 | 3.1e-13 / 3.0e-13 | 3.5e-16 / 4.0e-16 |
| Coated magnetic | 977 | dense | 1,954 / 0 | 6.3e-14 | 4.1e-14 / 6.0e-14 | 1.9e-16 / 2.5e-16 |
| Uneven magnetic | 4,000 | dense | 7,916 / 84 | 5.0e-14 | 1.1e-13 / 1.1e-13 | 7.5e-16 / 7.8e-16 |
| Coarse conductor | 160 | dense | 320 / 0 | 6.7e-14 | 7.7e-14 / 9.6e-14 | 2.1e-15 / 2.5e-15 |
| Coarse dielectric | 300 | dense | 414 / 186 | 2.6e-13 | 1.7e-13 / 2.2e-13 | 2.5e-15 / 2.0e-15 |
| Toothed conductor | 9,754 | hierarchical | 20,860 / 0 | 7.9e-15 | 2.2e-12 / 2.2e-12 | 6.0e-14 / 6.0e-14 |
| Mixed, large | 8,593 | dense | 22,534 / 0 | 3.0e-13 | 4.2e-13 / 3.8e-13 | 2.6e-15 / 2.8e-15 |
| Two-layer, large | 12,000 | hierarchical | 25,464 / 0 | 3.6e-14 | 9.0e-11 / 9.0e-11 | **3.3e-12 / 3.3e-12** |
| Uneven magnetic, large | 12,000 | hierarchical | 25,164 / 248 | 4.7e-15 | 1.9e-11 / 1.9e-11 | 1.4e-13 / 1.4e-13 |

- **No regression.** Largest field change 3.9e-13 of peak. Physical backward error at most 2.5e-13 on both arms. No field above 1e-10 on either arm. Ranks and coefficient counts identical between arms on every hierarchical case.
- **One inherited failure, unchanged.** The large two-layer body misses the 1e-12 equilibrated limit on all 722 columns on both arms with the same value, as it did in G2D-0041. Its field error against dense is 9.0e-11, nine tenths of the limit. The new routine neither causes nor cures it.

Timing, fresh processes, alternating order, three pairs per small shape (two lanes on separate cores):

| Shape | Wall change per pair | Median | Assembly |
|---|---|---|---|
| Star | −12.7, −15.5, −15.5 | −15.5% | −31.4% |
| Mixed | −17.8, −16.7, −15.3 | −16.7% | −28.8% |
| Two-layer | −17.2, −15.7, −14.2 | −15.7% | −32.9% |
| Coated magnetic | −18.7, −17.0, −21.7 | −18.7% | −35.7% |
| Uneven magnetic | −8.4, −8.9, −7.6 | −8.4% | −24.2% |
| Coarse conductor | −15.2, −8.5, −11.8 | −11.8% | −40.2% |
| Coarse dielectric | −11.9, −10.9, −13.0 | −11.9% | −30.1% |

All 21 pairs were faster. These are solver-call times; including interpreter start the gains are 6–15%. Cloud's −11.4% median and −24.7% assembly are in line with this. The large shapes are reported under G2D-0052.

## Cloud's figures

Recomputed from the published tables without their scripts: −11.39% and −8.98% wall, −13.55% and −10.78% solver, −24.67% and −17.03% assembly, 45 of 48 and 47 of 48 faster pairs, process-time sums, and the audit maxima and miss counts (2,701 equilibrated and 1,002 field misses, identical on both compressed arms). All match. Both evidence trees pass their checksum lists.

## Points for any production version

1. Field bytes change (rounding level), so any byte-identity baseline must be regenerated deliberately.
2. The prototype replaces a module function at run time and loads a locally built library. A production version needs a pinned build on each platform, with floating-point contraction disabled as here, and a defined behaviour when the library is absent.
3. The native routine holds no shared state, so concurrent calls are safe; the adapter's counters are test instrumentation and should not ship.
4. The shared 20-point angular rule limits the derivative block to about 1e-12 on both implementations. That is inherited and separate.

## Weaknesses of this review

- Linux only; the kernel was built with GCC 13 here against GCC 14 in Cloud's study.
- My double-precision reference has its own floor near 1e-14; the 40-digit check covered three pairs.
- One frequency per shape; no sweeps, bistatic or BoR runs of mine (BoR and higher orders do not use this routine).
- Timing used two concurrent lanes on a four-core host.
- I did not rerun Cloud's 31-case collection or their test suite.

## Files

- `scripts/kern.py`, `exact.py`: kernel studies. `scripts/one.py`, `shapes56.py`, `mfs.py`, `campaign.sh`, `an56.py`: solves, audits, timing.
- `results/kernel-summary.json`, `capture.jsonl`, `direct.jsonl`, `time.jsonl`, `summary.txt`.
