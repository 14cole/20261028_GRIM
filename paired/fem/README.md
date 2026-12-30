# Independent finite-panel spectral element calculation

The initial comparison used 160 or 320 aperture modes as they became available. The [final comparison](../references.csv) uses 320 for every case and reaches 0.02042 dB in HH. The largest initial disagreement with the independent [boundary calculation](../boundary/README.md) on **filled recess minus intact panel** was 0.02023 dB HH and 0.00676 dB VV over 21 case-frequency pairs at 37 looks each. Both maxima came from the deliberately narrow 0.1 mm slot E. At the half-degree spacing for A at 3 GHz the largest differences were 0.00340 and 0.000472 dB. All differential samples passed the declared reference screens. These numbers describe agreement between independent references. They do not bound absolute error or measure GHOST.

## Reading and rerunning the calculation

The files under out are named by case, frequency in GHz and two digits for polynomial order and grading depth. For example `out/A_3_64.npz` uses sixth order with four levels. Each archive includes plain (intact PEC), filled (filled minus intact) and empty (air-filled recess minus intact), in complex B units. Each field array contains HH then VV with columns in increasing angle order, indexed by angles in degrees. Use **filled directly**. Subtracting plain from it would subtract the intact solution twice. The suffix _half selects 361 looks at 0.5 degree spacing. The suffix _rotate selects an additional absorbing boundary test.

Run in this directory with the parent benchmark environment. The first two commands load the saved arrays. The others check the assembly or generate reference fields. To regenerate from scratch run collect.py and supplement.py with an empty out directory in a separate copy of the benchmark. The log times in collection.log and refine.log reflect a busy machine and must not be used to compare speed.

```sh
python report.py
python compare.py
python controls.py
python collect.py 43 54 64
python supplement.py
```

## Method

Solve for the axial electric field in HH and axial magnetic field in VV. The intact PEC body is the central rectangle of a three-by-three layout. The remaining eight rectangles extend into a perfectly matched layer (PML) through independently stretched horizontal and vertical coordinates. A ninth rectangular subdomain is the aperture cavity. This mesh uses no GHOST data except the nominal geometry, frequency and material definitions shared in cases.json.

In each subdomain the weak matrix has a tensor structure. For per-axis derivative and mass matrices K and M the Helmholtz form is

```
A = (Ky ⊗ Mx + My ⊗ Kx − k² eps mu My ⊗ Mx) / beta
beta = mu for HH, eps for VV.
```

Lobatto nodes and weights give diagonal per-axis masses and include all endpoints. Geometric subdivisions resolve the four outer PEC corners and both lips. Static condensation eliminates the interior from each rectangle. The inverse on interior nodes separates into two one-dimensional Dirichlet eigensystems with denominators lambda_x + lambda_y − k² eps mu. On real axes the stiffness inverse is formed from the static Green function and an element interior correction. This reduces loss of precision in low frequency modes on strongly graded grids. Each exterior rectangle contributes a dense trace map. Eliminating interfaces between exterior rectangles gives a complex symmetric map E from the intact exterior boundary trace to the integrated normal derivative into the metal, for outgoing waves. Setting Dirichlet walls and floor in HH, or eliminating them by natural flux in VV, gives the aperture map C from the cavity side. The normals in these two maps oppose each other.

Let p denote the incident plane wave sampled on the metal rectangle. With positive time convention and look vector d, p = exp(i k d·x). Its integrated derivative into the metal is q. Set b = E p − q. The exterior flux of the total field u on that contour is E u − b. Thus in HH the only nonzero boundary values are the internal mouth nodes m, and (E_mm + C) u_m = b_m. In VV the intact solution is u0 = E⁻¹ b. For v the loaded mouth trace including both lips, (I + (E⁻¹)_mm C) v = (u0)_m. Far-field reciprocity in the +i H0^(2)/4 convention gives B = bᵀ(p − u). The loaded changes follow directly.

```
HH   ΔB = −b_mᵀ (E_mm + C)⁻¹ b_m
VV   ΔB = (u0)_mᵀ C v.
```

The transpose is bilinear. No conjugation or subtraction of large far-field amplitudes enters either differential. The projected mouth admittances in controls.py use the separated sine and constant waveguide modes. With aperture width w, depth h and mu = 1, the first Dirichlet mode has eigenvalue r cot(r h), r² = k² eps − (pi/w)². The constant Neumann mode has eigenvalue −s tan(s h)/eps, s² = k² eps.

## Checks

* On a small real or stretched domain, the spectral condensation matched explicit full matrix elimination to 9.1e−15 of the largest entry. The mode controls at orders 3, 4 and 5 had largest relative errors of 0.000581, 0.0000402 and 0.00000554. See controls.log.
* The first change from 43 to 54 reached 0.31027 dB in E HH, above the 0.10 dB reference limit. The 54 to 64 change at fixed grading reached 0.01223 dB and 0.141% local complex error in HH, 0.00456 dB and 0.0783% local in VV. The intact D VV field at 3 GHz changed by up to 3.81% locally near a null, so it fails the complex screen there. We did not use that value to determine a differential. See report.log.
* For the 37-look cases, comparison with the highest available boundary resolution, 320 or 160 harmonics as recorded in compare.log, gave maximum complex discrepancies of 0.22946% and 0.07755% of the respective HH and VV differential peaks. At half-degree resolution for A at 3 GHz, the final spectral refinement changed levels by at most 0.001534 dB, and the 320-harmonic check agreed within 0.02008% of peak.
* An intact rectangle in B at 1 GHz agreed with [separate polygon quadrature](../../weak/README.md) within 0.000278% of peak. The open groove in D at 3 GHz agreed with [direct exterior integration](../../plane/README.md) in HH within 0.00253 dB and 0.02848% of peak. A 1% gain fault gave 0.971% peak error and tripped the 0.5% gate.
* Scaling A coordinates by 0.001 and wavenumber by 1,000 changed differential levels by at most 0.000121 dB. Mirroring the incident angles on symmetric D at 3 GHz changed levels by up to 0.00829 dB. It would be unsafe to claim exact discrete symmetry. Replacing the smoothly varying PML by constant exterior complex rotation at 3 GHz changed levels by at most 0.00365 dB on A, 0.00426 on D and 0.01558 on E. See supplement.log.

The calculations use straight PEC walls, isotropic homogeneous fill and the specified two-dimensional incidence. They say nothing about a finite length of seam, bonded layers beyond the slot or measurable visibility of the filling on its own. A stronger confirmation would vary the corner grading separately for each physical rectangle. The initial discrepancies on E suggest sensitivity to local resolution.
