# 2. What a fine pair on the smallest plate can check

**Keep the inexpensive check for now.** It made the same pass decision as four fine pairs on the unaltered metal dome. The largest true error was 1.523 dB. A fault confined to a different plate can pass, even at an internal check angle. A small change at the smallest radius is not a 3 dB accuracy guarantee for the extracted signal.

## What the code tests

In [fastener.py lines 313–321](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/bor/fastener.py#L313-L321) the solver runs four pairs at base density and just the smallest pair at the fine setting. Each pair contributes the feature field minus the plain field. Write Dᵢ for that difference on plate i, numbered 0 through 3 by increasing radius. At [lines 374–383 and 401–407](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/bor/fastener.py#L374-L407) the fine comparison is formed from

```
Dᵢ(base) + [D₀(fine) − D₀(base)]   for every i.
```

At each angle the fitted complex field is linear in the four inputs when the drawing, admittance and radii stay fixed. The same holds for the normal-incidence average of both polarizations. An error unique to plate 3 is present on both sides of this comparison and cancels in their complex difference. The gate also considers normalized changes and phases, and the seven-look residual can reject some contaminated signals. None of those checks makes the comparison sensitive to every such error.

## Unaltered solver versus all four actual fine pairs

The capture uses the [native ten-solve decision](runs/metal_16_meters/decision.json) for the 0.15 wavelength metal dome. Replaying the stored complex plate fields reproduces the published amplitudes to 1e−13 m and the maximum gate value to 1e−10 dB. I executed the other six solves with identical angles, flags, units and the same 1.5 density factor, then ran the native extraction and mesh policy with all four fine pairs.

| Comparison | VV max gate | HH max gate | VV peak-normalized complex change | HH peak-normalized complex change |
|---|---:|---:|---:|---:|
| Current shortcut, 10 solves | 0.00994 dB | 0.00957 dB | 0.129% | 0.116% |
| All four fine pairs, 16 solves | 0.00770 dB | 0.00574 dB | 0.163% | 0.066% |

Both passed. Across the 85 nonzero looks, the largest differences from the exact image solution for the published field were +0.526 dB VV and +1.523 dB HH. Using all four fine pairs for the answer instead gave +0.528 and +1.513 dB respectively. The extra six solves barely changed accuracy. The complex changes in this table use the base peak in each channel.

The mesh metric uses an added 3% peak amplitude in the dB comparison and separate complex and phase limits. The external error has **no** such floor. At 89.5° HH, the published solution differs by +1.523 dB at a depth of 88.39 dB, or just 0.000729% of the HH peak. For the reference, [a conducting mirror and spherical waves](../reference/README.md) solve a smooth hemisphere exactly. The measurements include faceting, finite-plate effects and the fit. No GHOST refinement is treated as the exact answer.

## Positive and negative controls

On a copy of the measured HH differences I changed the largest base plate at one look. I used the fitted response to a unit perturbation on that plate to choose a complex input increment that raises the published magnitude by 4 dB with no phase shift. Duplicate occurrences of that angle, including its internal check, get the same error. The corresponding fine plate remains unaltered. The angular samples and limits are unchanged.

| Look | Planted increment as % of feature plate peak | Disturbed / exact dBsm | Error | Reference depth | Magnitude error as % of HH peak | Seven-look residual vs 0.745 |
|---|---:|---:|---:|---:|---:|---:|
| 45° | 0.09177% | −47.272 / −51.205 | +3.933 dB | 8.804 dB | 20.789% | 0.278 |
| 85° | 0.00730% | −85.384 / −90.764 | +5.380 dB | 48.362 dB | 0.328% | 0.066 |

At 45° the injected error is 6.89% of that plate's local magnitude, and at 85° it is 0.586%. The current HH gate stays at 0.00957 dB in both cases. Moving the 45° fault to the smallest plate trips the gate at 4.677 dB. The weak 85° smallest-plate fault passes at 1.070 dB. Its normalized complex error is small and phase is checked only above the floor. This is a demonstration of observability. I did not see these faults in the unaltered calculation.

## Would a second fine pair help?

Using both end pairs costs 12 solves instead of 10. I tried substituting only their two true fine differences and also interpolating their corrections in radius. Neither consistently approached the actual fine result more closely on both polarizations. The largest discrepancies relative to the independent peak were 0.121% VV and 0.133% HH for the current estimate, 0.195% and 0.077% for substitution and 0.040% and 0.158% for interpolation.

| Planted 4 dB change, one radius at a time | Smallest only | Both ends, either rule | All four |
|---|---:|---:|---:|
| HH 45° | 1/4 caught | 2/4 caught | 4/4 caught |
| HH 85° | 0/4 caught | 0/4 caught | 0/4 caught |

The residual passed in every case. With four fine pairs the policy registered 3.752 dB at 45° and 0.636 dB at 85°. Every new pair improves coverage at that particular radius but even measuring all four does not fix the weak-angle policy. First keep these positive controls and measure a few coated parts on all four fine pairs. If weak levels matter, separately report a usable depth or require a tighter local comparison on request. A default extra pair has no demonstrated accuracy gain here.

## Repeat and audit

With the [review environment](../README.md) in `bench/third/plates`, run `python score.py`, `python strength.py` and `python second.py`. These checks need only the captured fields. The [raw inputs and decisions](runs/metal_16_meters), [per-look comparison](points.csv), [mesh checks](gates.csv), [planted faults](faults.csv), [input strength](strength.csv) and [second-pair test](second.csv) are stored. Run `python launch.py metal 16 meters more` in a fresh copy to solve from scratch. [Original protocol](PLAN.md) · [Fault protocol](CONTROLS.md) · [Second-pair follow-up](SECOND.md).

Confidence is high in the algebra and these gate decisions. One conducting dome cannot establish the incidence of such errors, particularly on coated skins. No assumption about the distribution of real mesh errors is justified here. Counts of solves are exact. No claim about the elapsed time ratio follows from them.

