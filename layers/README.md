# Item 5 — what to draw

These are starting rules for the sampled domains. They apply to **the total co-polar backscatter of a circular cylinder at normal incidence to its axis**, except for the stated strip test. They do not protect differences of fields or the frequency of a null. Let t = k0 d |sqrt(epsilon mu)| and let R be the outer radius for a backed layer, the middle radius for a free layer. Use the solid outside the suggested range when 3 dB matters. These ranges are empirical. They are not new acceptance gates.

| Model | Simple model supported here | Evidence | Draw the layer or validate separately |
|---|---|---|---|
| TYPE 2, backed coating on metal | t ≤ 0.30 and d/R ≤ 0.05 | 630 channel samples, largest absolute error 0.452 dB. Extending to t ≤ 0.60 gave 2.673 dB in 750 samples | Beyond 0.30 if margin matters, at coating terminations or for grazing propagation. Four failures even with d/R ≤ 0.05 at t ≤ 1.20 |
| Supplied FREDDY 30 mil example on metal, R = 51.562 mm | 1 to 18 GHz on the actual table grid, d/R = 0.01478, t ≤ 0.576 | 342 channel samples, worst 1.555 dB at 17.8 GHz VV. The actual 128-side .geo gave 1.545 dB at 0° there | Other stacks, edges, incidence or tighter error budgets require their own comparisons |
| TYPE 1 free cylindrical shell | t ≤ 0.15 and d/R ≤ 0.05 | 504 samples, worst 0.125 dB | Beyond the model limits, or where other material meets the layer |
| TYPE 1 open straight strip, HH | Only the 103 mm, 3 GHz cases in plane/run.py, d = 0.25 to 0.90 mm, real epsilon = 1.1 to 5.8, mu = 1 | 42 runs, 181 angles each. Worst 0.0548 dB, 39.01 dB below peak, 0.00709% magnitude error relative to peak | VV strip ends, bends, different losses or weak cancellation require an independent bulk check |

The 1,200 TYPE 2 samples use radii 5, 15, 51.562 and 100 mm, thicknesses 0.1, 0.25, 0.5, 0.762, 1 and 2 mm, frequencies 1, 3, 6, 10 and 18 GHz, both polarizations and the five relative (epsilon, mu) pairs (2.5, 1), (4−0.1i, 1), (5.8, 1), (6−1.5i, 1.6−0.45i), (10−5i, 1). Seventeen missed 3 dB. At 18 GHz, R = 5 mm, d = 2 mm, 4−0.1i, VV the outer impedance gives |B| = 4.848570 vs solid 0.692017, +16.91 dB, 628.38% complex field error. All azimuths on these smooth cylinders are at peak. Confidence is high for the continuous model. There is no evidence of a solver implementation fault here. A normal-incidence surface impedance ignores the dependence of the response on angular order.

## How to verify

From bench/layers run `python verify.py` for a fast second solution and the sign check. Run `python map.py` to regenerate grid.csv and `python replay.py` to exercise the supplied impedance example. Use the environment described in the bench instructions. log, verify.log and replay.log have the measured controls.

map.py propagates (u, u' / beta) through the layer in dimensionless radial coordinate k0 r with regular and outgoing Bessel solutions, matching to a regular interior or a metal floor and an exterior plane wave plus outgoing waves. The scalar impedance is i eta0 mu tan(t_complex)/sqrt(epsilon mu), referenced at the outer radius, except for the separate CSV sweep. For the transmitting sheet, replace tangential frequency by n/R in the two jumps and use the centered jump transfer matrix. The numbers compare the continuous models without mesh error. The strip rows instead compare certified GHOST against the physical rectangle using volume integration. The replay includes faceting. It differs from the smooth impedance answer by at most 0.00954 dB across 18 checks.

Increasing angular cutoff by 10 passed the 0.01 dB test. An air coating reproduced the smaller PEC cylinder within 9e−16 relative field, the file impedance agreed with the physical slab within 0.000000068 ohm, and direct radial integration (verify.py) agreed on four controls within 2.1e−11 relative field. No mesh agreement was used to establish the physical reference.

## A sign in the methods document

At tools/GHOST/NUMERICAL_METHODS.md:233 the minus before the tangential term **inside the brackets** should be plus. For spatial frequency s, the derivative of the scaled normal flux is (s²/beta − k0² alpha)u. Subtracting the corresponding propagation through air gives −[k0²(alpha−1) + (1−1/beta)s²]u. The implementation uses this sign, both in twod/formulations/thin_layer.py:225–239 and thin_layer_qualification.py:64–66. This is a documentation-only finding. For a VV plane slab at 60° from normal, epsilon = 4, mu = 1 and k0 d = 0.05, the printed sign gives +16.904 dB vs Fresnel at −18.035 dB relative to the angle peak, 75.28% peak complex error. The code gives +0.00566 dB. Halving thickness three times leaves the printed error above 16.90 dB while the implementation error falls below 0.00009 dB. Confidence high.

## Not checked

Sharp backed corners, arbitrary layer ends, actual curved TYPE 1 geometry playback, nonsmooth shells, noncircular flux concentrations, dispersive stacks beyond the example, and null protection. No universal cutoff follows from this grid.
