# Supplement to items 1 and 8. The HH polygon discrepancy

The polygon accounts for most of the remaining difference in the **open** groove case of `test_twod_small_bodies.py` at 3 GHz. The solver error partly cancels the drawing error. There is no 3 dB miss here. This directly tests the question left open in the earlier item reports.

| Pair, complex fields after subtracting the plain body | Largest error as % of smooth difference peak | Largest absolute level change |
|---|---:|---:|
| GHOST and smooth sector | 0.14618% | 0.012933 dB |
| Independent straight polygon and smooth sector | 0.15979% | 0.013900 dB |
| GHOST and independent straight polygon | 0.01376% | 0.001433 dB |

The outer circle has radius 50 mm and 240 chords apart from the four-chord mouth. The floor has radius 40 mm. The half opening is 0.0203 radians. For the seven views −90° to 90° every 30°, the difference peak is at 0°. There |ΔB| was 0.01120051 from GHOST, 0.01119898 on the independently solved polygon, and 0.01121691 from the independent sector series. At the weakest look, 18.72 dB down, the corresponding values were 0.00129788, 0.00129774 and 0.00129981.

The independent polygon solution uses [the exterior double layer](../plane/README.md) and subtracts its static diagonal part. We used 4, 6 and 8 Gauss nodes on the ordinary outer sides, six additional nodes per subinterval on the portions next to the groove, and increasing grading. The final change was 0.000241% of peak. The [192-mode smooth solution](../groove/README.md) changed 0.02530% in its last doubling. This latter uncertainty exceeds the solver-to-polygon discrepancy but leaves a clear margin on the majority test in PLAN.md. Converting to inches changed GHOST levels by less than 4e−11 dB. Scaling the polygon difference by 1.01 tripped the 0.05% test.

The stored polygon source integral uses −i H0^(2)/4, whereas B multiplies +i H0^(2)/4. The first raw diagnostic in measure.log compared opposite signs before the conversion. report.py converts the two independent polygon arrays before subtraction and checks the intact complex field against the analytic PEC circle. This check agrees to 0.00042% or better and fixes the sign independently of any groove fit. No limit changed. See summary.log for the corrected comparisons.

Run `python split/report.py` from bench. To regenerate, run `python split/measure.py meters` then repeat with inches, q4, q6 and q8. The log prints the raw amplitudes. No equivalent separation is claimed for the filled opening, VV, other widths or other frequencies.
