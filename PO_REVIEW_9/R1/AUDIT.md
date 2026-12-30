# R1 controls · A separate whole-surface reference

**The new whole-surface code matched the analytic PEC sphere within 0.022 dB on its finest grid and reproduced direct matrix solutions on two small four-fin controls within 5 × 10⁻¹² dB.**

[Uniform rule](audit_levels.csv) · [Graded rule](graded_levels.csv) · [Depth and cuts](audit_depth.csv) · [Uniform cost](audit_summary.csv) · [Graded cost](graded_summary.csv) · [Local integral checks](integrals.txt)

Run `bash PO_REVIEW_9/R1/audit.sh`. Codex developed the new geometry, integral code, quadrilateral basis, matrix solver and checks outside GRIM. This reference uses no GHOST operators, GRIM source, earlier triangular integration kernels or axial interfaces. Both the candidate and reference still solve perfect-conductor scattering numerically. Independent implementations can share an error in the physical model.

## Field equation and acceleration

[Mesh](mesh.py) · [Integrator](panels.cpp) · [Graded integration](enhanced.cpp) · [Solve](whole.py) · [Verification](audit.py)

Cover the entire boundary in bilinear quadrilaterals, allowing an edge to collapse at either pole. Use the four lowest-order Raviart–Thomas functions with unit outward edge flux on the reference square. The divergence-preserving surface map cancels the area Jacobian in the double integral. For example, the first vector after this cancellation is (u − 1) ∂x/∂u and its mapped divergence factor is one. A shared edge uses opposite signs on its two panels. No flux degree of freedom is assigned to the collapsed edge.

With exp(+iωt) the electric field matrix integrates (fᵢ · fⱼ − div fᵢ div fⱼ / k²) exp(−ikR)/(4πR). The incident and receiving functionals b integrate the same exp(+ik d · x) phase for look direction d. The complex monostatic amplitude in meters is −bᵀ A⁻¹ b /(4π). Use an ordinary transpose. Level is 10 log₁₀(4π |F|²) dBsm.

To avoid forming a dense matrix with every wall and fin unknown at once, start with the complete polygonal wall. Let E select **all** edges touching a panel under a fin, including the footprint perimeter. Constrain their coefficients to zero. Introduce separate functions on the fins with a matching wall half on every real root edge. Call their interaction with the old wall B and their self matrix C. All matrices are integrated on the actual panels. Solve the bordered system

```
[ A    E   B ] [ x ]   [ b_wall ]
[ Eᵀ   0   0 ] [ λ ] = [   0    ]
[ Bᵀ   0   C ] [ y ]   [ b_fin  ]
```

The auxiliary multipliers impose Eᵀx = 0 exactly. Eliminating x leaves the finite Schur complement of this system. In particular the old wall inside each footprint carries no current. A Fourier transform around the complete wall diagonalizes A. All discrete angular indices are kept. One wall index m contributes to arm sector m modulo four. The solver uses all four complex sectors, with opposite indices paired for the receiving transpose. There is no mode truncation, subtraction of bare far fields, physical-optics approximation or surface partition across the length.

## Two different checks

* [Sphere at 3 GHz](sphere_3.png) · [5 GHz](sphere_5.png). A 46 mm radius conducting sphere centered 83 mm above the origin checks magnitude and two-way phase. The independent analytic series uses spherical Bessel and outgoing Hankel functions and the translation factor exp(2ik z₀ sin elevation). Orders 26 and 46 give indistinguishable levels to 10⁻¹¹ dB. On the graded rule, maximum discrepancies at 288, 1,152 and 4,608 panels were 0.583, 0.108 and 0.0215 dB at 3 GHz and 0.211, 0.030 and 0.00458 dB at 5 GHz. The finest grids cost 1.03 and 0.96 CPU seconds, 124 and 132 MiB cumulative process peak. The ungraded rule reached 0.0218 and 0.00457 dB or better.
* [Dense matrix at 3 GHz](dense_3.png) · [5 GHz](dense_5.png). Two deliberately short, coarsely meshed, flat-ended conductors with four fins test the reduction. One uses centered tips and the other offset tips. The direct calculation deletes the constrained functions, forms the physical matrix and solves every incidence separately as a batch. Its 624 physical faces have 1,152 shared flux unknowns. It uses the same panel integrals. The largest complex relative difference was below 3 × 10⁻¹⁴ across both rules. This tests the algebra only. The timing columns in the dense rows are for the direct solve and its process high-water mark. The residual and condition columns describe the reduced systems.

Each control uses azimuths 0°–85° by 5° from +x toward +y, one symmetry period, elevations −60°, 0° and +60° from the waterline, VV and HH. Depth is below the sampled reference peak on that cut. All 1,728 signed comparisons including weak looks remained within 3 dB. At 25°/+60° VV on the finest graded sphere, 3 GHz gave −24.428 dBsm versus −24.436 analytic (+0.008 dB), 5 GHz −20.337 versus −20.333 (−0.005 dB before rounding), both at peak. For the 5 GHz dense test at 25°/+60° HH both methods gave −12.696 dBsm at 2.213 dB down, difference below 10⁻¹¹ dB.

## Narrow panels

The ordinary rule separates self pairs by the two parameter differences and edge pairs by the along-edge difference and the two normal distances. It integrates Gauss nodes after rescaling by the largest difference. Static self, common-edge and corner integrals on unit squares matched closed-form values to within 1.3 × 10⁻¹². [The test](kernel_check.py) also checks signs, additive assembly and reciprocity.

At the tapered nose ordinary quadrature can still be inaccurate. The graded variant resolves the small radial difference on slender panels and uses the larger radial coordinate as an extra scale for a collapsed endpoint. On six local 5 GHz interactions of the actual nose, the largest matrix discrepancy fell from 76.38% to 0.022% against a higher-order graded calculation. The finer comparison changes by less than 0.0001% against the highest order on those interactions. These are local matrix tests. The vehicle-level sensitivity and its independent comparisons must be measured separately.
