# Item 1 supplement. Supplied coating examples

The submission names the coated examples at 3 GHz among eight newly admitted runs, without giving all eight input and setting combinations. The two tests here use the literal PEC and impedance-backed TYPE 4 examples under tools/GHOST/ghost_backend/geometry/geometries/material_examples. Both have an 80 mm square core inside a 100 mm square with relative permittivity 2.8 − 0.06i. The second has a surface impedance of 35 + 8i ohms. We used the file N values, Automatic, and 22 directions from 0° to 90° including 12°, 48° and 86°. The omission of other directions and cases limits the conclusion.

## Results

Both files passed Automatic and published cubic fields with maximum reported condition estimates of 16,447 for metal and 2,836 for impedance. Repeating in inches shifted levels by less than 1e−12 dB. All 88 comparisons passed. Each row shows the direction of largest absolute dB discrepancy for that channel and case.

| Backing and channel | Angle | GHOST magnitude | Independent magnitude | Error dB | Below channel peak dB | Magnitude error % of peak | Last reference change, max dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| PEC HH | 60° | 3.92796586 | 3.92795300 | +0.00002843 | 7.35 | 0.00014051 | 0.00007631 |
| PEC VV | 35° | 0.76735086 | 0.76734848 | +0.00002694 | 21.63 | 0.00002571 | 0.00004731 |
| Impedance HH | 45° | 1.37659722 | 1.37659541 | +0.00001143 | 12.74 | 0.00003035 | 0.00000136 |
| Impedance VV | 55° | 0.34271682 | 0.34271722 | −0.00001019 | 25.43 | 0.00000628 | 0.00007861 |

Last reference changes reach 0.000541% of peak complex amplitude, larger than some measured discrepancies. The evidence supports the 3 dB target for these two cases. It does not establish the last quoted digit or identify all eight admission changes.

## Independent reference

The scalar weak operator has stiffness divided by beta and mass times −k² alpha. Use (alpha, beta) = (epsilon, mu) for HH and the reverse for VV. The tensor mesh is aligned with all eight faces. The conducting interior is absent. For each nonzero surface impedance Z the Robin term adds a boundary mass times ik times the ratio eta0/Z in HH or Z/eta0 in VV. PEC means a pinned electric trace or zero normal magnetic flux. The weak forcing transfers the incident trace and flux across the auxiliary square of half-width 60 mm. A stretched absorbing region truncates the exterior. The outgoing projection is the complex bilinear product of the transfer load and the total interior field. The checks compare magnitudes.

The successive polynomial orders and grading depths were (4,2), (5,3) and (5,4). The last two grids differ in corner grading. Removing the coating and setting a PEC core in HH gave agreement with independent boundary quadrature to 0.000521 then 0.000049 dB. The corresponding maximum magnitude errors were 0.00228% then 0.000218% of peak. A 2% injected field gain fails the 1% peak test. See PLAN.md for the original gates.

## Reproduction

Run `python examples/check.py` from bench to check stored fields. Use `python examples/check.py build` for the full calculation. The stored results used the same method in two batches. The PEC run and bare-square controls are in result.log. The separate impedance run in ibc.log used batch.py to parallelize the reference orders, so the repeat impedance stage of the first driver was stopped. All files use HH then VV and ascending angle order. summary.log records the first and last reference changes, unit checks, worst angle, actual and reference |B|, signed level error in dB, level below peak with sign, magnitude error in percent of peak at that angle, maximum percent over the cut and injected error.
