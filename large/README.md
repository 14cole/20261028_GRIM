# Item 10. Thin metal at grazing incidence

The compressed GHOST HH result passed every sampled look on an isolated zero-thickness PEC strip. At 1 GHz the lengths are roughly 30, 60, and 150 m. Views come from the strip end at 0° and broadside at 90°. We checked 24 angles at each density, including 0.01° and 0.1° from end-on. The full list is A in strip.py. All runs report the FMM backend, up to 10,009 unknowns. These are linear single-polarization diagnostic solves with their algebraic checks. There is no mesh certificate here.

| Length / wavelength | Panels per wavelength | Worst angle, degrees | Difference, dB | Depth, dB | Magnitude error, % peak there | Max dB from 0 to 5° |
|---:|---:|---:|---:|---:|---:|---:|
|100|12|88|+0.001706|49.664|0.00006458|0.000585|
|100|20|88|+0.001051|49.664|0.00003976|0.000203|
|200|12|89|+0.001124|50.937|0.00003674|0.000584|
|200|20|89|+0.000682|50.937|0.00002228|0.000202|
|500|12|75|+0.001356|62.921|0.00001116|0.000586|
|500|20|75|+0.000826|62.921|0.00000680|0.000203|

At the largest dB difference GHOST gave a magnitude of 4.13153687 and the integral reference gave 4.13072531. At 500 wavelengths we reached 69.94 dB down. Across all 144 points the largest magnitude error was 0.000080% of the corresponding sampled peak. The injected amplitude fault gave 1% and triggered the 0.5% limit. The first geometry repeated in inches within 2e−12 dB. Reflection about broadside agreed to 3e−13 relative.

[PLAN.md](PLAN.md) derives the independent cosine product quadrature. The static limit agreed to 9e−13 relative and parity reduction agreed with the full quadrature to 9e−16 of peak. Increasing spectral resolution from 4,000 to 5,000 on the largest strip changed levels by at most 3.1e−11 dB. This measures numerical agreement, without establishing an error bound. NPY files store complex B amplitudes in angle order. From bench run

```sh
python large/check.py
python large/strip.py control
python large/strip.py ref 100 8
python large/strip.py ref 100 10
python large/strip.py meters 100 12
python large/strip.py meters 100 20
python large/strip.py inches 100 12
```

Repeat the four reference and meter calls with 200 and 500. The open strip has no cavity, thickness, dielectric, or near-contact interactions. VV, ducts, trapped modes, arbitrary edges, and behavior between the sampled directions remain open.
