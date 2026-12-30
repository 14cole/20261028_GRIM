# Item 1 — the 512 switch matters for a difference of runs

I found no confirmed example here of two individually accepted polynomial orders both missing the same **whole-body** level by 3 dB. There is a reproducible failure when two such runs are subtracted. It survives the unit conversion and higher-order independent quadrature. The trigger is a change in mesh policy across the pair. This matters when the signal of interest is the change in the surface.

At 3 GHz, take a centered rectangular PEC body 1.115 by 0.152 m with a centered open notch on top. Compare with the same plain rectangle, retaining the endpoints of the notch mouth. Compute the magnitude **after complex subtraction**. These are HH amplitudes |B|, with scattering width |B|²/(4k). The cut is 0° to 90° every 5° from the horizontal, 90° broadside. Percentages below use absolute magnitude error divided by the independent difference peak. The panel column uses the plain panel peak instead.

| Width × depth, mm | Angle | GHOST | Independent | Error dB | Below difference peak dB | Error % | Below panel peak dB | Error % of panel |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.08 × 0.16 | 0° | 0.0001782624 | 0.00000007312 | +67.740 | 46.881 | 1103.601 | 185.657 | 0.00012706 |
| 0.08 × 0.16 | 90° | 0.000066361 | 0.000016146 | +12.277 | 0.000 | 311.000 | 138.776 | 0.00003580 |
| 0.50 × 1.00 | 0° | 0.0001786544 | 0.0000028565 | +35.924 | 46.881 | 27.868 | 153.821 | 0.00012535 |
| 0.50 × 1.00 | 15° | 0.000262959 | 0.000036631 | +17.121 | 24.721 | 35.879 | 131.661 | 0.00016138 |
| 0.50 × 1.00 | 20° | 0.000205399 | 0.000070241 | +9.320 | 19.066 | 21.426 | 126.006 | 0.00009637 |
| 0.50 × 1.00 | 40° | 0.000172389 | 0.000258321 | −3.513 | 7.755 | 13.622 | 114.695 | 0.00006127 |

See tools/GHOST/ghost_backend/twod/adaptive_geometry.py:9,130–140 and adaptivity.py:362–380. At N=0 the plain input has 511 reference panels and the slotted one 513, before grading. The former keeps all panels, the latter coarsens by eight. Both P2/P3 comparisons certify, with 535 and 91 panels respectively. For 0.5 mm, reported maximum level changes were 0.0000735 and 0.00693 dB. Each whole result is within 0.00062 dB of the independent solution on the cut. These certificates say nothing about subtracting the results. This is a high-confidence limitation for the two specified geometries. It is not evidence that the filling alone is observable against the panel. Neither case includes a filler.

## Smallest intervention to investigate

The following numbers are worst absolute dB errors in the top 30 dB of **the difference**. A test-only threshold of 514 keeps both N=0 runs on the original full panels. No file in GRIM changed.

| Experiment | 0.5 mm | 0.08 mm |
|---|---:|---:|
| Automatic N=0 | 17.121 | 48.143 |
| Same drawings in inches | 17.121 | 48.143 |
| Change only the in-process cutoff for this pair | 0.758 | 2.279 |
| Both below cutoff, N=−19 | 0.790 | 2.573 |
| Both above cutoff, N=−21 | 3.640 | untested |

In the 0.08 mm case the full-panel experiment still misses by 10.23 dB at 5° outside the top 30. The experiment increased the slotted mesh from 91 to 537 panels. First try an opt-in paired comparison that retains the common exterior discretization, vetoes asymmetric coarsening, and reports convergence on the difference. Cost can be substantial. A global shift to 514 just moves the discontinuity. No need for a new coupled solver is established.

## Independent reference and reproduction

From bench, run `python plane/quick.py` to check the stored cases and fault in seconds. Add `--live` to solve the 0.5 mm pair again, or run `python plane/seam.py .00008 auto`. Replace auto by inch or matched for the unit and N controls. Run `python plane/pair.py .0005` for the threshold-only experiment. To rebuild each saved complex reference use `python plane/seam.py .0005 ref` and `python plane/seam.py .00008 ref`.

The exterior Dirichlet double-layer representation uses Gauss–Legendre Nyström samples on each face, a geometrically refined rule at vertices, zero self kernel on the straight face and exact static constant-density correction. The Laplace double-layer principal value applied to 1 is −1/2. The derivation and circular control of this representation are in weak. A first implementation without the constant subtraction and with insufficient quadrature did not converge on a different, 150 mm high panel. See initial_* logs, excluded. For the 152 mm test, order and depth (10,9), (13,10), (16,11) give final changes below 0.000004 dB across all sampled differential levels. Changes in inches were below 0.001 dB. The reference is empirical numerical evidence. A second kind of solution for the precise notched body would further test it.

## Other attacks

* `python plane/run.py` regenerates 103 cases, of which two explicit N=4 requests correctly failed the density floor. results.jsonl stores the worst sampled angle per run. Of 101 successes, 57 used the polynomial pair. There were 18 HH dielectric fin contacts and near contacts (permittivity 4, 5, 5.8, clearance 0, 1 or 50 micrometers), with maximum difference 0.0204 dB and reference change up to 0.0612 dB at the flagged angles. The independent volume method has larger uncertainty than some of the measured differences.
* `python plane/contact.py` checks the six welded cases in VV, 0 through 180° every 15°. All used P2/P3. Worst difference 0.02965 dB at 165°, 32.01 dB down, maximum magnitude discrepancy across that cut 0.08384% of peak. Independent tensor spectral elements solve the scalar magnetic equation with separate sheet lips. Add ikR/eta times the weak jump product and impose incident flux forcing on the two lips. Integrate the material contrast and the magnetic jump against the outgoing projection. Orders 4 to 5 with deeper grading and a thicker absorbing exterior changed levels by at most 0.0661 dB. Magnetic-volume and high sheet resistance controls were within 0.08% relative field.
* `python plane/jump.py` and `python plane/deeper.py` address tests/test_twod_corner_grading.py:125–151 directly. The adaptive test gave condition 774612.90. The independent spectral-element box couples total field to exterior scattered field through a rectangle. The plate has an impedance jump of 200 ohms to PEC at the ends of the absorber. The worst HH discrepancy at 75° fell from 0.08181 dB at three grading levels to 0.01929 dB at six, with a final change of 0.00804 dB. VV was within 0.00013 dB with a last change under 0.006 dB. Bare-metal HH agreed with the boundary integral within 0.000021 dB. The discarded first FEM projection failed the PEC control, as recorded in PLAN.md. The higher test limit looks reasonable for the three original looks. This is no blanket endorsement of 1e6.
* The isolated 150 mm PEC strip changes by about 0.000041 dB at 72.5° crossing N=511 to 512. See reference.py for the spectral integration, disk and capacity checks. The 1% amplitude fault in case 42 gave 0.99984% peak error, tripping the 0.5% check. Thin layers use the linear path. See layers for those results.
* For the 5.1 GHz dielectric and pure magnetic rectangles the initial 32 by 16 volume grid did not meet the reference criterion at some angles. refine.py uses FFT convolution and GMRES on up to 256 by 128 cells at the worst initial angles. At 51.5°, property 5.8, the apparent 0.97 dB discrepancy shrank to 0.01445 dB (last change 0.04347 dB). At 0°, property 16, it shrank to 0.00148 dB (last change 0.00442 dB). The two scalar problems coincide by duality. The 10 by 5 micrometer rectangle N=4 gave raw condition 1413938 with a low-frequency gate and 0.000016 dB discrepancy. All comparisons use amplitudes, including below the display floor.

## Not checked

No application visibility threshold, independent full VV near-gap sweep, exhaustive search near resonances, strong magnetic multilayer survey, verification of the eight previously refused examples as a group, or the filled-groove polygon error. Later checks cover [two supplied examples](../examples/README.md) and [the open HH groove](../split/README.md). The seam ablation is a mechanism check, not a speed comparison. See round/README.md for the separate dielectric tip, edge, magnetic and coating results.
