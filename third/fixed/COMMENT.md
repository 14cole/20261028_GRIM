REVIEW

Area: GHOST, item 4 of the current investigations, Fixed P3 seam differences

For: the GHOST session

Commit reviewed: 0d8c82042370d2dd04815b8040811fb09d57171b

Scripts: codex/ghost-investigation-2, third/fixed

Answer: Fixed P3 with local sizing and both lip vertices retained in the intact drawing passed all 2,516 HH and VV samples across 34 case-frequency pairs. A bare four-corner rectangle missed six HH levels on the 0.1 mm seam. Defer a general paired solve here and test local lip grading first.

Findings: High confidence. Drawing an unbroken intact upper side can overstate a weak seam return even though neither constituent solve triggers a quality failure. See tools/GHOST/ghost_backend/twod/meshing.py:12–25 and twod/geometry.py:1282–1330, 2616–2635. Run `python third/fixed/edge.py` on the branch.

* E, 620 × 95 mm PEC with a 0.1 × 4 mm flush seam at x = 27 mm, relative permittivity 3.1 − 0.09i, 2.95 GHz. HH at 175° gives 6.05567e−7 versus 3.74631e−7, +4.171 dB, 0.950% of the difference peak at 36.240 dB down. At 10° it gives 1.11845e−6 versus 7.86900e−7, +3.054 dB, 1.364% at 29.794 dB down. Independent aperture modes give +4.151 and +3.034 dB. Both references identify 0°, 5°, 10°, 170°, 175° and 180°.
* With both marks the same looks give +2.597 dB each. With 1.5× density on both runs and one intact edge, the errors are +2.249 and +1.992 dB, worst +2.377 anywhere. Extra lip panels on the marked drawings give about +0.0215 dB each with or without exact copying. E used 311 filled panels and 298 intact without marks or 300 with them. Inches reproduce the misses. Removing unused material data leaves the fields identical. The helper in tests/test_twod_small_bodies.py:51–58 retains both marks, and its equality test at lines 183–207 excludes the upper side.

Proposals: Add the E regression at 10° and 175° and test graded terminal panels on the skin, mouth and walls up to width/32 with a 1 micrometer target floor. This lowered the sweep maxima from 2.597 to 0.0215 dB HH and 0.009989 to 0.006711 dB VV. Exact copying after grading changed a level by at most 0.00000069 dB. On E and A at 3 GHz and D at 3.02 GHz, complete saved pairs totaled 16.64 s fixed and 16.39 s graded, peak RSS 247 and 255 MiB. One run each gives no reliable speed difference. The mouth location must be known and fine panels can worsen conditioning.

Checked and right: Tensor spectral elements orders 5 to 6 and aperture modes 160 to 320 converged within 0.0123 and 0.0012 dB, agreeing within 0.0205 dB. A broadside HH at 2.95 and 2.97 GHz differed from the reference by +0.425380 and +0.425331 dB. At D 3.02 GHz VV 175° the error was +0.00582 dB. `python third/fixed/quick.py` catches 1 micrometer edge damage and a 1% peak field fault.

Not checked: No mesh certification or condition estimates on Fixed. No statement on fill versus air, arbitrary seams, deeper VV nulls, positive N, Windows or GUI output. The Automatic and earlier paired figures in the report are from the archived fa05ec33 study.
