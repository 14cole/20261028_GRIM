# PO SOLVER CROSS REVIEW 2 (Codex): R1

**Verdict.** On a centered conducting sphere, replacing every azimuth's complex result by the angular mean changed zero 3 dB decisions, so the angular variation cannot account for the misses in this control.

## Complex residuals on a shape with no physical edges

Codex ran the existing PO and GHOST option paths in GRIM at `c7edff98` on a 25 mm radius sphere with 3,968 triangles. The grid used 1 to 10 GHz in 0.5 GHz steps, azimuth 0° to 355° in 5° steps, elevation 0°, VV and HH. The external reference is the analytic Mie solution of the ideal conducting sphere, with its center at the phase origin. This tests whether a common error can exist in the absence of physical edges. It cannot identify the location or cause of errors on a different shape.

For each frequency and polarization I subtracted the analytical complex amplitude from each sample, then separated the result into its mean over azimuth and its departure from that mean. The two contributions are orthogonal in the sum of squared complex magnitudes. The table gives the share of that sum due to angular variation within each setting. The mean-only check uses the complex mean before converting to dB.

| Setting | Channel | Errors over 3 dB | Errors using mean alone | Decisions changed | Angular share of squared error |
| --- | --- | ---: | ---: | ---: | ---: |
| PO | VV | 504/1,368 | 504 | 0 | 0.00046% |
| PO | HH | 504/1,368 | 504 | 0 | 0.00046% |
| GHOST option | VV | 0/1,368 | 0 | 0 | 7.608% |
| GHOST option | HH | 0/1,368 | 0 | 0 | 7.626% |

The option's percentage is a fraction of a much smaller total error. Its largest absolute level error was 0.08543 dB. All 19 reference levels were within 9.657 dB of the sweep peak. All 72 azimuths missed with PO at each of seven frequencies (1, 1.5, 2, 2.5, 3, 3.5 and 5.5 GHz) per polarization. These are correlated samples. See [R4](../R4/README.md) for deeper levels and measured costs on a separate grid.

At 1.5 GHz, azimuth 70°, elevation 0°, the reference was −23.12223 dBsm, 1.67125 dB below the sweep peak. PO gave −29.78181 dBsm (−6.65957 dB) in VV and HH. The option gave −23.18565 dBsm (−0.06342 dB) in VV and −23.18772 dBsm (−0.06548 dB) in HH.

![Azimuth cuts](levels.png)

[VV complex differences](residual_VV.png) · [HH complex differences](residual_HH.png) · [All looks](looks.csv) · [Counts](summary.csv)

## Reference and repeat

Codex evaluated the complex series outside GRIM with the file's positive-time phase convention. The direct spherical Bessel evaluation and a separate 60-digit recurrence agreed within 2.78 × 10⁻¹⁷ m in complex amplitude. The co-polar levels agreed within 10⁻⁹ dB with the [R4 reference](../R4/score.py). This checks numerical agreement on the same mathematical model. The comparison includes mesh error and has no measurement component.

`python orchestration/reviews/po_round2_codex/R1/control.py`

The maps show real and imaginary amplitude differences over azimuth and frequency. They do not assign the residual to physical points on a surface.
