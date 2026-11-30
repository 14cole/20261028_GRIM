# A literal two-junction test ready for the next solver

At 5 GHz this asymmetric 73 mm-wide polygon contains a slanted material seam with two genuine air/dielectric/dielectric junctions. The two lossy magnetic media have (εr, μr) of (2.7−0.11i, 1.1−0.025i) and (5.4−0.34i, 1.45−0.12i). All edges are literal line segments. The two exterior chains are clockwise. The type-5 seam points from its bottom endpoint to its top endpoint, with material 1 on its normal side. The arrays contain absolute complex fields for both polarizations and 180 monostatic angles at 2° increments.

We checked three identities or refinements with GHOST at the survey baseline and its condition and linear-solver quality gates enabled.

| Control | Maximum relative difference TE / TM |
|---|---:|
| Two material entries with identical physical constants, including the seam, vs homogeneous body with seam removed, fine P3 | 2.73e−10 / 4.80e−11 |
| Reverse the seam and exchange its positive and negative material IDs on the contrasted body, coarse P3 | 4.18e−14 / 4.64e−14 |
| Two P3 meshes, 1.8 mm to 1.1 mm maximum element, real contrast | 1.27e−8 / 1.44e−9 |
| P2 against P3 at 1.1 mm maximum element, real contrast | 8.74e−8 / 6.32e−8 |

Changing the material of the second region produces a far-field change larger than the homogeneous reference peak in TE, and 99% of peak in TM. Those large changes make this a sensitive test of material assignment. The fine equal-seam P3 trial with eight grading layers triggered the native condition gate (1.36507e6 above 1e6). The tabulated fine controls used six layers. A failed trial is retained. All costs and fields are in results/.

This is a reference fixture for **a future multi-material solver**. The equal-material and orientation identities follow from the physical problem, but the contrasted field presently comes from a single solver family. For an independent review, use a second implementation at real contrast and an independent corner or volume discretization. Implement separate unknown traces and the correct oriented transmission conditions across each interface; touching regions cannot be handled by merely placing two closed scattering contours next to one another.

Run `OPENBLAS_NUM_THREADS=1 python witness.py /path/to/0ebf027 contrast 3 .0011 6` for the fine reference. The same syntax accepts `plain`, `equal`, `contrast`, or `reverse`, polynomial degree, maximum element length in metres and endpoint dyadic grading depth. `python witness.py score` checks archived controls.
