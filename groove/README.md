# Item 8, the circular-sector groove subproblem

Only the independent series and fixture portion is covered here. The reviewed commit is `fa05ec33a64eaa92e19c48f14e9de294d378a9a5`. No production solve enters the comparison.

## Answer

The reference in `tools/GHOST/tests/test_twod_small_bodies.py` is accurate at the dimensions actually asserted in that file. At 3 GHz, outer radius 50 mm, groove radius 40 mm, half-angle 0.0203 rad and seven looks, the worst HH disagreement is 0.00179 dB for the groove minus intact cylinder. Even the HH change from air to fill agrees within 0.00185 dB. The independent last modal change is comparable. Quoting more significant digits as accuracy would be inappropriate.

| Nominal field difference | Largest discrepancy as % of peak field | Largest absolute dB error | 96 to 192 modes, % of peak |
|---|---:|---:|---:|
| HH open minus intact | 0.02053 | 0.001783 | 0.02530 |
| HH filled minus intact | 0.02053 | 0.001783 | 0.02530 |
| HH filled minus open | 0.02128 | 0.001848 | 0.02474 |
| VV open minus intact | 0.000293 | 0.000026 | 0.000341 |
| VV filled minus intact | 0.000259 | 0.000023 | 0.000139 |
| VV filled minus open | 0.001274 | 0.000111 | 0.000502 |

Peaks are separate for each row, over all seven independent complex amplitudes. Percentages use absolute complex differences. The dB error is 20 log10 of the magnitude ratio at the same angle. See sector.csv for individual errors and levels below peak. The nominal HH 48 to 96 mode change was as large as 0.06492% of peak. Doubling the outer azimuthal cutoff from 180000 to 360000 changed the nominal HH results by less than 0.000059% of peak.

## Test-helper finding

A 9 degree full opening gives no usable analytic reference. The helper returns NaNs in both polarizations at all seven angles, for empty and filled slots. High confidence, limited to the test helper. With half-angle pi/40, angular order 20 is an integer. At lines 103–104 the negative-exponent radial solution is evaluated with parameter 1 − 20. At line 67 the denominator of term 20 is exactly zero. In fact the loop reaches this singularity for positive integer orders through 39. The current asserted slot's first nonzero order exceeds 77.

The field error, its percentage of peak, and its dB error are undefined for NaN. For the filled sector at zero look angle, the independent HH value is 0.16695339 − 0.04873695i and VV is −2.38886792 + 0.26178905i, both at the reference peak. These are numerical estimates, with final mode changes of 0.02551% for HH and 0.00067% for VV. Moving the half-angle by ±0.00001% also yields finite values from the helper. The probe changes only the second radial solution at the singular exponents in memory. It uses x^v Y_v(x), together with its scaled derivative, since Y_v supplies a linearly independent companion to J_v when the exponents are integers. For both polarizations and both fills the worst disagreement after the substitution is 0.01736% of peak or 0.00151 dB. That intervention is a proposal for the reference code alone. A general implementation would also need to check near-integer loss of precision, large arguments, and radial poles.

## Derivation

Use exp(+i omega t), angle theta about the center of the aperture, exterior wavenumber k, outer radius R, floor radius b, opening W = 2 half, and s = theta/W + 1/2. The incident scalar plane wave from angle alpha has cylindrical coefficients i^n exp(−i n alpha). Write H for the outgoing Hankel function of the second kind at kR. The intact PEC field vanishes on the circle for HH. For VV its radial derivative vanishes. The Bessel Wronskian gives the remaining intact traces for each incident harmonic.

| Channel | Unknown on opening | Intact forcing after factoring out incident coefficient | Exterior multiplier |
|---|---|---|---|
| HH | Ez | 2i / (pi R H) | k H′ / H |
| VV | radial derivative of exterior Hz | −2i / (pi R k H′) | H / (k H′) |

The unknown vanishes on the rest of the circle. Expand it on the unit interval using normalized sine modes in HH and cosine modes including the constant in VV. For mode m the radial factor f solves

```
f_tt = [nu² − eps k² b² exp(2t)] f
t = log(r/b),   nu = m pi/W.
```

At t = 0 impose f = 0 in HH and f_t = 0 in VV. Integrate both states after removing exp(nu t). For nu log(R/b) > 24 the reflected evanescent term is exponentially small in the cases here. Evaluate the regular Bessel logarithmic derivative by a continued fraction. With L = f_t / (R f) at the mouth, the interior multiplier is L in HH and eps / L in VV. The latter follows because the exterior derivative equals the interior derivative divided by eps.

For normalized mode g_m define T_mn as the integral over unit s of g_m(s) exp(i n W (s−1/2)). Integrating the two exponentials of the sine or cosine gives the shifted sinc functions in independent.py. If D is the diagonal exterior multiplier and Z the interior multiplier, the tested system and the outgoing Fourier coefficients are

```
[Z − W/(2 pi) T D T*] a = T [intact forcing times incident coefficient]
c = W/(2 pi) T* a / H       in HH
c = W/(2 pi) T* a / (k H′)  in VV
B = −4i sum_n c_n i^n exp(i n alpha).
```

Here T* is conjugate transpose. The final factor follows from the far-field asymptote of H and the stored +i H0(2)/4 kernel. Pairing positive and negative orders decouples even and odd aperture modes. Off resonance the products of the two transforms have denominators (x_m−y_n)(x_l−y_n), with x_m = (m pi)² and y_n = (nW)². Partial fractions reduce each long cross sum to a divided difference of two single sums. Near a vanishing denominator the code uses the direct sinc projection. This construction uses no edge-weighted polynomial basis or radial power series from the repository.

## Controls

* At a perfectly conducting circular surface the HH field vanishes. Moving the surface inward by distance d gives first-order boundary data d times the intact radial derivative. In VV the first-order radial derivative data are −k² d u − (d u_theta)_theta / R². The latter expression includes the end terms of the recessed interval. Integration by parts transfers one angular derivative onto the receiving field. This gives shape() in independent.py, evaluated by quadrature of intact-cylinder waves without waveguide eigenfunctions. For air, shrinking depth while increasing resolution took the disagreement with this derivative from 3.44% to 0.0792% of peak HH and from 1.56% to 0.0358% VV. The final control uses 512 modes. The extreme small depth is for checking the derivative only.
* A direct Fourier projection with positive and negative harmonics matched the accelerated exterior maps within 4e−15 relative. Log-radius integration or the evanescent fraction matched explicit J and Y solutions within 1.3e−13 relative at tested orders. For outgoing orders 64 through 98, direct Hankel derivatives and the tail prescription agree within 1.4e−13.
* Changing SI lengths to mm and k to inverse mm changed normalized results by less than 1e−15. A deliberate 1% factor error in the material-side operator changed the fields by 0.586% of peak in HH and 1.144% in VV. Both exceed the preregistered 0.1% gate.

## Reproduction and scope

With the prescribed checkout and environment run from the directory containing grim, bench and venv.

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
cd bench/groove
python compare.py
python fixtures.py
```

The first command after changing directories is a short reproduction of the nonfinite case. The second checks the saved complex fields. For a full regeneration run `python compare.py --full`, `python controls.py`, `python units.py` and `python repair_probe.py`. The saved fields in fields.csv contain only the independent answers. To regenerate them directly without importing GHOST, use `python fixtures.py --build`. To reuse the independent columns of a completed sweep, use `python fixtures.py --extract`. The helper `fixtures.check(label, pol, fill, angles, samples)` checks an array against the stored fields. Labels are nominal or integer, fillings are air, fill or fill-air. Amplitudes are GHOST 2D B in the expansion above with the center of the groove at look zero. Fill uses relative permittivity 3.1 − 0.09i and unit relative permeability.

The [follow-up polygon check](../split/README.md) covers production Automatic and the split between polygon and solver for the nominal open HH case. The same split for VV and filled grooves, arbitrary radii, other material models and higher frequencies remains open. Holding an angular cutoff or the test helper's 39 radial series terms fixed at larger kR may give very different results. These are fixtures for the stated circular sectors.
