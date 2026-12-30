# UPD-264 review, assignment 3

## What matters for a user

A coarse **direct, uncertified N = 1** solve moved **19.89 dB** when the relative permittivity changed by just 0.00000001. The two shells are lossless, magnetic and deliberately tuned close to a cancellation. This is a stress case. The direct result metadata reported no warnings. **Production certification correctly refused both weak ties.** For the 19.89 dB jump case it reported a 27.9547 dB change in both channels. At the nearby weaker physical return it reported 12.5457 dB. These diagnostics use the level floor in `runs/quality.py` lines 589–592. See cases 26 and 27. The 19.89 dB value compares two direct material settings, while the certification values compare two meshes of a fixed material.

The short exposed conductor bands were accurate at the sampled frequencies even when they received zero magnetic rows. Do not use this small set of axial looks as proof that every internal resonance is suppressed.

## Material rank crossing

The outer radius is 50 mm. A metal sphere of radius 30 mm sits inside two layers. The first, with relative epsilon 4 and mu 1, ends at 40 mm. The outer layer has mu 2.9594931779767175 and epsilon 4 / mu + delta. All three surfaces have the same 28 meridian chords in the base drawing. N = 1 requests one element per chord. The frequency is **4.183842704275 GHz**. Both channels coincide on axis at 0°. The three direct calls kept all 84 elements fixed. The condition estimates were 8946 to 9103.

| Case | Delta | Phases in degrees, exterior then outer then inner | GHOST dBsm | Change from tie |
|---:|---:|---|---:|---:|
| 24 | −0.00000001 | 0, −15, −30 | −64.76038 | +12.07936 dB |
| 23 | 0 | 0, −15, −15 | −76.83973 | 0.00000 dB |
| 25 | +0.00000001 | 0, −30, −15 | −56.95020 | +19.88953 dB |

The step to case 25 changes the magnitude by **4.2392%** and the complex field by **4.3585%** of the smooth reference peak. The exact smooth-sphere return at the tie is −30.42335 dBsm. The corresponding positive perturbation changes smooth Mie by just 0.00000860 dB, or 0.000100% in complex amplitude. The smooth sphere is 0.0 dB below its own angular peak at every angle. The actual 28-chord drawing is a different target. A vector spherical wave projection on its faces gives **−36.95034 dBsm** at the tie. From orders 124 to 184 to 240 it moved 0.00307 then 0.00136 dB. The last boundary residual was 2.55%. Direct N = 1 is **39.88939 dB** below that same-drawing reference with an absolute magnitude error of **98.99%** and a complex field difference of **100.18%** of the fitted axial amplitude. This is 0 dB below the peak of the single sampled aspect. No angular sweep of the polygon is implied. The rank step accounts for the discontinuity. The much larger absolute error is already present on the coarse mesh.

**Why the step is numerical.** `tools/GHOST/ghost_backend/bor/solver.py` lines 151–156 round the real part of the permittivity-permeability product to 12 places, then rotate each region's equations by −15° per position in the sorted list of distinct values. Lines 6306–6309 use those weights. The same pair repeated in inches with reversed material IDs within 0.000000001 dB. I then kept the physical materials exactly at the tie and changed only the assigned phases to those of each side. These interventions reproduced the two original sides within 0.000603 dB and 0.000137% of the smooth reference peak. See `offset-frozen.jsonl`. No changes to GHOST or its stored inputs were needed. Confidence in the discontinuity is high. Confidence in the size of the absolute same-drawing error is moderate to high because the projection is a converging independent numerical fit.

### A nearby frequency separates mesh and drawing errors

At the lower size parameter 4.380342952191863, the rank step from the tie to the positive side is only −0.36409 dB but changes the complex field by 9.68% of the smooth reference peak. Holding all materials exactly at the tie and substituting only the observed weights reproduced the two live sides to within 0.000023 dB. Reversing material IDs and using inches reproduced the tie within 0.000000001 dB.

| Case | Chords per surface | N | GHOST dBsm | Fit on those chords, dBsm | Error, dB | Complex error as % of axial fit |
|---:|---:|---:|---:|---:|---:|---:|
| 17 | 28 | 1 | −34.24585 | −52.07552 | +17.82967 | 679.20 |
| 20 | 28 | 2 | −47.67951 | −52.07552 | +4.39600 | 65.90 |
| 21 | 56 | 1 | −39.72462 | −38.45988 | −1.26474 | 13.57 |
| 22 | 28, inner layer split at 35 mm | 1 | −32.89173 | −52.07552 | +19.18379 | 810.95 |

Cases 20 and 21 have 56 elements on each surface but represent distinct shapes. Case 22 adds a physically invisible interface with another ID for identical material. It changes the result by +1.35412 dB, or 20.52% of the smooth reference peak in complex amplitude. The fixed 28-chord projection changed 0.02078, 0.00921 and 0.000006 dB through orders 124, 184, 240 and 268. Its last residual was 2.72%. The smooth Mie answer, −35.73789 dBsm, is accidentally close in magnitude to case 17 despite a complex error of 218.16% and opposite signs in both components. Refinement in `bor/dispatch.py` lines 292–304 and 539–558 keeps each point on its original chord.

At the original, less sensitive size parameter 2, outer mu 2 and epsilon 2 + delta, the largest side or tie change was 0.000793 dB or less. Adding the invisible inner interface changed the level by at most 0.000750 dB. The largest difference from smooth Mie in these runs was 0.01606 dB. A large step is not universal.

## Short exposed metal sections

In `bor/constraints.py` lines 114–126, four nodes at each off-axis end stay purely electric. `bor/solver.py` lines 6317–6322, 6352–6354 and 6595–6604 select and apply the magnetic rows. Air-filled caps close onto a metal sphere with a bare belt between colatitudes 78° and 102°. The measured rows per component were 0, 0, 0, 1, 2, 3 and 4 for 6 through 12 bare nodes, respectively. The sampled size parameters were 2.746450977262262 and 4.497902867366973, each 1.001 times a smooth-cavity root. The two roots solve (x j₁(x))′ = 0 and j₁(x) = 0.

The worst direct result against the same metal polygon was −0.01213 dB at the higher frequency with eight nodes, no active magnetic rows and a reported condition estimate of 415410. The independent dipole fit differs from GHOST by 0.17882% of the axial fit. Across both polarizations the smooth PEC comparison was within 0.02258 dB. Changing two cap IDs to one left the result unchanged. Switching to inches changed the level by less than 0.000000001 dB. The 8-to-9 node step also changes the drawing itself. The fitted fields account for most of the small observed shift. Case 33 certified the eight-node belt near the TM root. Refinement changed the belt from 8 to 15 nodes and the active rows from 0 to 7 per component. The published field differed by −0.00561 dB and 0.06635% from the same-polygon fit even though the condition estimate reached 2404675. Across all probes, 33 public calls produced 30 direct results, one certified result and two appropriate refusals. Four further calls changed only the weights in memory.

## Suggested first step and limits

Keep both tie geometries as regression cases against the certified entry point. The extra batch cost is two coarse and two refined axial solves. Use `python quick.py` for a fast readback of the archived evidence and independent smooth fields. `python quick.py --live 23 25` reruns the decisive direct pair, and `python compare.py` reports the facet controls. See [methods and reproduction](METHODS.md). A 1.5 gain injected into case 1 changed its scored error from −0.01522 to +3.50660 dB, crossing the frozen 3 dB gate.

The material pair was chosen to stress a cancellation, direct calls use explicit positive N, and the evidence covers one angle only. I did not complete the off-axis scans, a fine search for a true pole, all shell sizes and losses, or dissimilar caps. There is no estimate of how frequently this happens in practice. No recommendation to change equation weights follows from these direct runs. Any such proposal would first need to retest the internal resonances the weighting is intended to prevent.
