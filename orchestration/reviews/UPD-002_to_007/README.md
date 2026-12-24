# Review of UPD-002 to UPD-007, FREDDY

Six commits in a row on `claude/confident-hypatia-i1019o`, and the corrections in 918fb384. Two independent reviews of
each update, 2026-12-24. **All six are merged into `main`.** Nothing outside FREDDY changes.

| Update | Commit | First review |
|---|---|---|
| UPD-002 Directional TE, series mixing, power check | 5397bf90 | Good. All three corrections match exact solutions; `main` was up to 41% off for series mixing. |
| UPD-003 Faster inverse design | 967752d3 | Good. Same scores as before within 1.2e-13 dB. |
| UPD-004 Extra impedance rows | a12f4f52 | Changes requested, points 4 to 9. The exported numbers were right. |
| UPD-005 Faster studies | f226873d | Good. 160 studies equal, 2,609 cases match an independent solver. |
| UPD-006 Flake and fibre particles | 45773a3d | Changes requested, points 10 and 11. Spheres are unchanged, and the shape formulas are right to 1e-11. |
| UPD-007 Material Data Tools | 47739329 | Changes requested, points 1 to 3. Fits, causality check and Flip sign were right. |

**Check of the corrections.** All points are settled; for point 13 the README now explains the limit instead. The four
scripts below show none of the faults. 90 random stacks were exported before and after: 81 nominal files are identical, the
9 that used to fail are now written, and all agree with a separate transmission-line calculation to 4e-9 in reflection.
The tolerance bounds hold the same rows without the added ones. 378 random lossy mixtures are unchanged. All 33 test files
pass on Windows, and so do the 12 area checks that pass on `main`.

Run a script below with `run.sh CHECKOUT SCRIPT`. Set `PYTHON` to the Python that has the packages.

## Had to be fixed before the merge

**UPD-007, S-parameter tool** (`s_parameters.py`; its slabs come from a separate field matching)

1. **A file whose S12 and S22 are zero gives wrong values.** Averaging both directions is on by default and halves S11
    and S21. 5 mm foam comes out as ε 1.07−0.67j, μ 1.01−0.65j instead of 1.08−0.002j and 1, without a note. One-way
    measurements are commonly stored with zeros there. Ignore S12 and S22 when they are zero throughout and say so, and
    add a note when S12 and S21 clearly differ.
2. **Correct measurements of resonant magnetic absorbers are refused.** Near a resonance the phase through the sample
    really rises with frequency. 66 of 200 noise-free samples were refused, and the message sends the user to the
    e^(−iωt) option, which then shows values that are far off without saying so. Give a clear note instead of refusing,
    naming both causes. Don't just drop the test: it catches files with the wrong convention.
3. Thick resonant samples can get the wrong phase branch without a note, about 7% of them. Nearly all of these show gain,
    which a passive sample can't have, so say so at extraction and not only when saving.

**UPD-004, impedance export** (`exports.py`)

4. **With tolerances on, stacks of lossless layers no longer export.** 4 of 5 work on `main`, none here: the added rows sit
   beside the resonance, where the tolerance range holds an infinite impedance. Compute the tolerance envelope for the
   requested rows only, and always write the nominal file. That also settles point 6.
5. **Sweeps of more than about 61,000 rows are refused.** The test points go to the solver in one call, over its 512 MiB
   limit. Send them in parts.
6. Exports with tolerances take about ten times longer (1.8 s became 20 s) and can't be stopped.
7. The bandwidth in Run details comes from the requested rows and the one on the Results panel from the exported rows. One
   run shows 0.479 and 0.992 GHz. The panel is right.
8. The note about added rows, and the warning that a resonance is still unresolved, appear only behind "Run details…".
9. The coating check quotes the error with added rows even when the box is off. An older project opened after the box was
   cleared leaves it off, although the submission says it is on.

**UPD-006, particles**

10. **Bruggeman picks a wrong root when every material is exactly lossless and one has a negative real part**
   (`lossless_bruggeman.py`). Host 2.436 with 15% of −39.29 as flakes gives 649.5; with a loss of 1e-9 it gives
   −0.205−2.153j, which is right. 257 of 300 random cases are wrong. Spheres are right.
11. A recipe search with flat-lying particles and Bruggeman ends with "No physically valid recipe was found…". The preview
   gives the real reason; check it once before the search starts.

## Smaller points

12. **UPD-003: inverse design stops with an error for stacks of more than about 100 highly conductive layers**, which
   `main` computes (`many_layers.py`). In `inverse_kernel.py` the pair p, q grows with every layer. Divide both by the
   larger one after each layer.
13. Already on `main`: the oblique TE refusal looks at the material files only. A permeability tolerance on a directional
    layer can still break its assumption, by about 0.7 dB at ±5%.
14. Small: the causality check can call a coarse table impossible, and a fit's error figure can hide a wrong loss in a
    low-loss material. Adding a mix with flat-lying particles as a layer doesn't repeat that it holds at normal incidence.

## Not checked by anybody

Real measured S-parameter files.

## A freeze during these checks

The hand-off check stopped answering once on Windows, then passed 100 of 100 times, on `main` and with these updates. The
cause is older than FREDDY's updates and sits in the main window: see [`../window_freeze/README.md`](../window_freeze/README.md).
