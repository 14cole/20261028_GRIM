# 1. Four-plate extraction on a conducting plane

The practical question is whether the computed signal of a small part survives subtraction and removal of the plate edge. I used the public fastener entry point and captured the complex contributions before any combination. The analytic reference uses no plates.

## Geometry, convention and tests

The default run uses four paired plates and an extra finer pair on the smallest plate. One run covers 43 requested angles from normal to exact grazing, plus seven internal checks, at 10 GHz. The planes in this study extend to infinity in the physical reference. Radii are in free-space wavelengths. The input meridian uses 16 equal-angular chords for each quarter circle. Angle 0 is the symmetry axis. The positive-time complex field has RCS 4π times squared amplitude. The difference is taken before computing levels. I report 20 log10 of the observed magnitude divided by its reference. Percentages of the peak are absolute magnitude error divided by the highest reference magnitude in that channel and case. Complex error includes phase. See [all levels](points.csv) for both and for reference depths. Omit the exact grazing HH zero from dB statistics.

[The reference](../reference/README.md) continues the part through its conducting mirror. It uses the vector spherical waves for two incidences, including the non-backscatter angle 2θ. Increasing the expansion by 14 terms left every scored look within the preregistered tolerance. Independent outward radial integration checked partial waves, and the small-sphere PEC limit checked phase and normalization. This is a comparison with the intended smooth surface, including the effects of drawing it with chords.

## Real fastener calculations

Both complete public runs passed. The base fields met the independent target in **170 of 170** nonzero measurements. Both HH endpoints at 90° were correctly zero. The peak for each polarization is the maximum of the corresponding reference cut.

| Radius in wavelengths and material | Polarization | Worst absolute dB, top 30 dB | Worst signed error, all looks | Angle | Depth | % of peak |
|---|---|---:|---:|---:|---:|---:|
| 0.15 PEC | VV | 0.526 | +0.526 dB | 90° | 0.00 dB | 6.247% |
| 0.15 PEC | HH | 0.571 | +1.523 dB | 89.5° | 88.39 dB | 0.000729% |
| 0.10 PEC core, resin to 0.15 | VV | 0.550 | −0.550 dB | 10° | 19.59 dB | 0.644% |
| 0.10 PEC core, resin to 0.15 | HH | 0.550 | +1.073 dB | 87° | 53.51 dB | 0.02774% |

The resin has relative ε = 3.1 − 0.09i and μ = 1. Only the protrusion is coated. All skin outside it is metal. The top 30 dB contained 149 of the 170 nonzero samples. The HH cuts extend 116.35 and 112.60 dB below peak. The worst absolute phase discrepancy in the top 30 dB was 5.03°. A small change on refinement gave little indication of the true extraction error. The largest dB gate metrics were 0.00994 and 0.0532 dB, respectively. See the [metal decision](runs/metal_16_meters/decision.json) and [resin decision](runs/resin_16_meters/decision.json).

The [normal-incidence control](AXIS.md) doubled the input to 32 chords per quadrant in inches and recomputed all four base pairs. Compared with the reference, the errors were +0.0182 dB for metal and +0.0360 dB for resin. Changes from the full 16-chord runs were +0.00847 dB and +0.02436 dB. This combines the change of units with redrawing the profile. Run `python axis.py` to recheck [the records](axis.log). This single angle received no certificate.

## A weak plug in a coated skin

I tested a different problem on a coating that extends to the rim. A flush cylindrical plug, radius 0.12 wavelength, occupies the full depth of a grounded 0.02 wavelength layer with ε = 3 − 0.03i and μ = 1. Only the plug permittivity changes. These are **normal-incidence diagnostics** using the four underlying base pairs and the GHOST extraction, including the average of both polarizations at 0°. They lack both the seven-angle check and a mesh certificate. The two polarizations coincide at this angle.

| Added relative permittivity | Fitted return |
|---|---:|
| 0.003 | −141.103 dBsm |
| 0.0015 | −142.094 dBsm |
| 0.00075 | −142.634 dBsm |
| 0 | −146.771 dBsm |

With equal materials there is no physical feature. The two numerical drawings still differ and leave 1.29e−8 m in amplitude after extraction. The independent first-order field for the largest perturbation is only 5.50e−9 m. The uncorrected complex amplitudes failed the 1% contrast scaling check by a wide margin. The relative discrepancy |F(0.003) − 2 F(0.0015)| / |F(0.003)| was 78.46%. A true null has no finite relative dB error. The reference is an exact derivative at zero, so **no direct finite-contrast dB error is assigned**. Subtracting the measured zero case did not restore scaling. At zero the material ranks also tie, so there is no basis for assuming a common numerical offset across that change.

**Differences between positive contrasts preserved the derivative.** The four plain-plate fields repeated exactly over the three positive contrasts. Define F(u) as the fitted complex response for a permittivity increment u. Compare twice [F(0.003) − F(0.0015)] with four times [F(0.0015) − F(0.00075)]. These estimate the same first-order field for an increment of 0.003, cancelling a common bias. The second contrast interval was held back until after the original scaling failure. The two complex estimates differed by 0.00631%, passing the separate 1% slope check. Their magnitude errors against the independent derivative were −0.1794 dB and −0.1788 dB, about 2.04% of the only sampled reference magnitude. Both had −1.16° phase error. This is evidence for estimating a material sensitivity with two nearby, strictly positive contrasts in this example. It does not validate the absolute plug field, establish the cause of the bias or support a general paired solver.

See the [weak-plug controls and independent derivation](../reference/README.md#weak-flush-plug), the [third contrast plan](SLOPE.md), the [saved plate fields](axial/) and [numerical checks](slope.log). Run `python slope.py` for the short checks or `python axial.py weak half null quarter` in a fresh copy to generate the fields.

## Exact grazing with a layer of air

A uniform air layer above a conducting ground does not change the physical echo. At exactly 90° the code can instead turn a finite VV peak into zero. This is an error of the transfer operator. No value of the incoming finite-plate differences can reverse the zero.

- [fastener.py, lines 243–254](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/bor/fastener.py#L243-L254) computes q = sqrt(εμ − sin²θ). For unit air at grazing, q = 0. In VV the first grounded layer gives 0/0. In HH it divides by q. The VV result is NaN. [Line 291](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/bor/fastener.py#L291) therefore skips VV and retains its initial zero.
- For a shorted air line of thickness d, the normalized VV impedance is i cosθ tan(k d cosθ). Its limit is exactly zero. The correct VV echo at 90° for the 0.15 wavelength metal dome is 0.00840341057 m in amplitude, at the reference peak. Forcing the echo to zero loses 100% of peak, with no finite dB ratio. In a replay of the measured bare plate differences, the analytic limiting law gives 0.00892834311 m, +0.52631 dB or 6.247% of peak, equal to the actual bare result.
- [transfer.py](transfer.py) runs the air drawing through parsing, plate generation, material lookup and transfer. It reuses the measured differences from the 16-chord metal run in every case. [Results](air.csv) are unchanged across four thicknesses, meters and inches and 16 vs 32 input chords. A separate supplied nonzero vector in [airlimit.py](airlimit.py) confirms the selection does not depend on the plate inputs. Confidence is high in the endpoint failure. Whether this explicit [air drawing](air.geo) reaches publication in a complete native run remains unverified.
- [airfix.py](airfix.py) in the bench factors tan(k d q)/q out of the layer update and uses k d at q = 0. Eight air cases gave finite limits and all 24 other lossy cases agreed with the submitted law to relative and absolute tolerances 1e−12. No extra solves. First add the two endpoint limits to a unit test. Check multilayer stacks and poles before using this proposal more broadly. A correct limit at grazing says nothing about the model for an air interface at other angles.

## Can an edge wave hide in the fit?

Yes, on manufactured inputs. This tests detection. It does not establish the strength of edge returns on a physical part.

The production radii differ by λ/3. A wave making a round trip to the rim acquires an extra phase −4π n/3 on each step. At n = 1.5 that is one full turn. The adjacent complex returns then look nearly identical even as the radius changes. For a grounded dielectric layer ε = 8 − 0.05i, thickness 0.086871969 λ, the independently solved TM mode has n = 1.49996638 − 0.00737805i. This leaves 96.957% of the preceding amplitude and changes phase by only 0.0081° per step before geometric spreading.

I constructed the front factor using erfcx, set the edge-free field to 1 and added this round trip with initial amplitude −0.5 and 1/r spreading. The prescribed seven-angle VV residual was 0.730953 against a 0.736 limit for a radius of 0.12 λ. The fit returned 0.615035 at 45° in place of 1, −4.222 dB and 38.497% of peak at 0 dB down. This is one channel's residual test [at lines 384–389](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/bor/fastener.py#L384-L389). The undisturbed channel gives zero residual. The example uses a check angle. The error does not require a look outside the seven. Holding out a fifth radius 2.28 λ, the known-front prediction missed by 86.14% in relative norm. That diagnostic ignores other allowable rays. Adding the exact injected phase and spreading as a second basis recovered the constructed value to 2e−15. Real mode amplitudes, phases and extra rays need independent validation.

[Full stress table](synthetic.csv) uses 3,655 settings per channel per layout, including repeated zero controls, and counts a miss if any look from 0 to 85° exceeds 3 dB before the normal-incidence polarization average. The HH probes are generic phase disturbances. Only the example above identifies a TM mode with VV. These counts are stress cases, not probabilities.

| Margins in wavelengths | Channel | Accepted with a miss | Rejected, all looks accurate | Total rejected |
|---|---|---:|---:|---:|
| 2, 2⅓, 2⅔, 3 | VV | 58 | 307 | 1,660 |
| 2, 2⅓, 2⅔, 3 | HH | 158 | 405 | 1,599 |
| 2, 2.23, 2.61, 3.11 | VV | 0 | 426 | 2,459 |
| 2, 2.23, 2.61, 3.11 | HH | 0 | 654 | 2,462 |

The uneven sequence still produced large raw errors. It rejected more results. For the selected physical-index disturbance it raised the residual to 3.930 and the error at 75° to +6.25 dB. I would first try one withheld plate pair when a supported mode nearly repeats. That adds two solves to ten for a flagged run. Compare its physical false alarms and detection to an independent coated-skin field before considering a default change. The fitted phase can be ill-conditioned if it looks like the direct term. A residual by itself cannot establish a 3 dB bound.

## Reproduce

With the [review environment](../README.md), work from `bench/third/plates`. Run `python score.py`, `python transfer.py`, `python airfix.py` and `python wavecheck.py` for the short checks using stored inputs. The last script re-solves the dispersion relation and selected cases, then counts the table. Use `python hidden.py` to rebuild that table and `python airlimit.py` for the additional endpoint check. For the longer native solves use `python launch.py metal 16 meters more` and `python launch.py resin`, then `python score.py --save`. Run in a clean copy when reproducing files. The extra refinements test [the certificate](CERTIFICATE.md).

The [initial cases](PLAN.md), [endpoint and wave supplement](SUPPLEMENT.md) and [additional controls](CONTROLS.md) record the scope before those experiments. No gate was changed.

## Not checked

The 0.42 wavelength metal body, magnetic shell, the guide's rivets, a thickness sweep on physical parts and a complete explicit-air run are outside this result. Only the metal dome has all four pairs at the fine setting. No timing conclusions, Windows tests, Assembly placements, curved host surfaces or frequency generalization. Strong evidence on a small coated projection above PEC leaves the distinct problem of a projection on an absorbing or guiding skin open.
