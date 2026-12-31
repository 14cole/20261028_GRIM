# Round 17 R4 · Is the symmetric T8 current physical?

**Verdict.** The 10 GHz T8 spike drives a large electric field inside a closed conductor, and canceling its root signature fixes some looks at 10 GHz while breaking others just 100 kHz away.

[How the test works](method.md) · [Current and field distribution](profile.png) · [Held predictions](prediction.png) · [All levels](levels.csv.gz) · [Interior records](probes.csv.gz) · [Checks](checks.csv)

Codex built both numerical solvers outside GRIM. The [coupled calculation](../R6) uses 13,104 triangles on the finned band and 733 meridian intervals through ±40 angular orders on the two round ends. The separate [whole-vehicle F871](../R3) uses 87,840 quadrilaterals and 175,584 fluxes. Use the original tapered drawing A, 96 × 8 inches with four 76.2 mm span fins. At each frequency keep all 432 VV and HH levels at 0° through 355° by 5°, with −60°, 0° and +60° elevation from the waterline. There are 108 distinct incident columns under quarter turns. The upper frequency is a diagnostic step just beyond the 10 GHz limit.

## The field inside should vanish

Measure the part unchanged by a quarter turn, in Cartesian frames that rotate with the fins. Normalize to a unit plane wave before the projection. Use the same 124 body and 24 fin points in the two solvers. The nearest body point is 24.88 mm inside the surface. Fin clearances are 2.53 to 2.77 mm. None of these sites was used for the W1 reference's additional interior equations. Pool squared component magnitudes over sites and distinct looks, then take the square root. Body and fin RMS are separate.

|Method|9.9999 GHz body|Fin|10 GHz body|Fin|10.0001 GHz body|Fin|
|---|---:|---:|---:|---:|---:|---:|
|T8|0.329|0.575|**27.474**|**8.426**|0.352|0.529|
|T8 with root coefficient zero|0.472|0.730|0.347|0.557|0.323|0.530|
|T8c|0.408|0.440|0.672|0.436|0.369|0.422|
|T12|0.240|0.346|2.381|1.666|0.228|0.119|
|L12|0.101|0.103|0.143|0.100|0.397|0.100|
|G12|0.664|0.199|0.174|0.086|0.137|0.082|
|F871|0.0354|0.0927|0.0342|0.0887|0.0330|0.0837|
|W1|0.00360|0.01447|0.00361|0.01448|0.00361|0.01448|

The field error extends far forward of the fin roots. The strongest of 31 distinct body sites at 10 GHz is at z = 857.33 mm, with T8 RMS 59.92 across directions, versus 0.0153 for F871. At the fin sites the band's 27.86 RMS and the round ends' 26.69 RMS partly cancel to leave 8.43 including incidence. On L12 the corresponding signed sum leaves 0.100. See the [source checks](sources.csv), [site values](sites.csv), [all spaces](inside.csv) and [cuts](inside_cuts.csv).

![Physical field and current comparison](profile.png)

## The root detects a wall current

Use the [Round 16 T8 integration change](../../PO_REVIEW_16/R6) on 54 alternating incident columns to define one signed spatial pattern across 168 root fluxes. Excite the coupled equations directly with that pattern as a reciprocal source. Compare this new current with the independently computed [weakest singular direction](../R6) of the surface operator. At 10 GHz the complex alignments are 0.999997 for physical current on the band and 0.999984 for the interior field. Both comparisons remove arbitrary overall scale and phase.

The wall occupies 52.95% of the triangular band area and carries **98.13%** of the weakest T8 direction's integrated squared current density. This includes 5.99% on wall triangles touching the root edges. The first fin strip carries 1.33%, the other 11 strips 0.53% and the tip caps 0.016%. These fractions exclude the round ends. They locate this current on the band and say nothing directly about its share of radiated power. [Physical partition](surface.csv) · [Direction comparisons](directions.csv)

Freeze the response at 10 GHz. Use only the change in the solved root coefficient to predict the complex interior change on the 54 other incident columns. This tests the link from current to field. It requires the solved currents at both frequencies.

|Frequency step|Body change RMS|Body prediction error|Fin change RMS|Fin prediction error|
|---|---:|---:|---:|---:|
|10 GHz to −100 kHz offset|27.339|0.585%|8.373|2.853%|
|10 GHz to +100 kHz offset|27.686|0.549%|8.459|2.635%|
|Lower to upper offset|0.377|33.55%|0.206|80.93%|

The good agreement needs the spike in the comparison. Between the two offsets alone, the same pattern explains the change poorly. On T8c and T12, even the steps from the center give at least 37% body and 77% fin prediction errors. [Prediction plot](prediction.png) · [Complex-vector errors](transfer.csv) · [Per-look tests](transfer.csv.gz)

## What happens if that root coefficient is forced to zero?

Subtract the reciprocal response times the observed coefficient, including its effect on the two round ends. Keep the other three rotation sectors unchanged. This inserts an extra source into the current equations. It is a diagnostic with no demonstrated transfer to another vehicle.

Out of 432 levels at each frequency, count a miss when the absolute difference exceeds 3 dB. Gains and losses count threshold crossings against F871. The depth split counts misses after cancellation in the 372 samples less than 10 dB down and the other 60 samples 10 to 20 dB down. No samples were deeper.

|GHz|T8 misses|T8 zero misses|Gains|Losses|Zero misses by depth|Misses against W1, before → after|
|---:|---:|---:|---:|---:|---|---|
|9.9999|136|176|24|64|120 / 56|140 → 168|
|10|284|156|128|0|104 / 52|284 → 148|
|10.0001|160|168|12|20|116 / 52|156 → 160|

At 10 GHz the interior RMS falls on all 108 distinct looks in both groups. At 9.9999 GHz it falls on only 17 body and 12 fin looks. Even restricting the lower frequency to the 372 samples where all five reference levels agree within 0.5 dB leaves 24 gains and 44 losses.

Three examples show why cancellation would be unsafe as a correction. Difference is trial minus F871. Depth uses the F871 peak of the same elevation and polarization cut. The last column spans the ordinary and four body-fit prescriptions. At 10 GHz the earlier eight numerical controls span 0.254 dB on the first look and 0.427 dB on the second. Neither spread bounds absolute error.

|GHz|Azimuth|Elevation|Pol.|F871 dBsm|Depth dB|T8 dBsm|Difference dB|T8 zero dBsm|Difference dB|Five-level span dB|
|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
|10|55°|−60°|VV|−20.713|1.376|−5.424|+15.289|−21.140|−0.427|0.111|
|10|75°|−60°|HH|−22.973|1.616|−0.014|+22.959|−39.491|−16.519|0.302|
|9.9999|85°|+60°|HH|−30.906|7.902|−32.656|−1.749|−70.024|−39.117|0.445|

[Summary](summary.csv) · [Cuts](cuts.csv) · [Depth bins](depth.csv) · [Reference agreement](agreement.csv)

|GHz|Levels and signed differences|Other coupled spaces|Interior RMS over azimuth|
|---:|---|---|---|
|9.9999|[T8 and T8 zero](low.png)|[T8c, T12, L12, G12](low_control.png)|[Body and fins](low_probe.png)|
|10|[T8 and T8 zero](center.png)|[T8c, T12, L12, G12](center_control.png)|[Body and fins](center_probe.png)|
|10.0001|[T8 and T8 zero](high.png)|[T8c, T12, L12, G12](high_control.png)|[Body and fins](high_probe.png)|

## What the diagnostics establish

Increasing the interior integration orders changes any of the five solved fields by at most 2.82 × 10⁻⁹ in relative norm. The largest individual component change is 1.07 × 10⁻⁶ or less. Direct forward substitution checks all 21 signed end orders at all frequencies within 3.87 × 10⁻¹⁴. A separate Cartesian dyadic integration on actual basis functions agrees within 4.10 × 10⁻¹³ per support. With a prescribed current on a 203.2 mm sphere at 10 GHz the worst relative field error for orders ±4 falls from 6.31% to 1.60%, 0.400% and 0.100% as the meridian count doubles from 24 to 192. Omitting either cap leaves over 36% error. These tests check evaluation of the fields for given currents. They provide no bound on the true return of the vehicle.

The [timing record](timing.csv) gives 14.97 to 15.07 CPU seconds per frequency for the two probe integrations, all five interior solutions and the extra reciprocal solve together. The reciprocal solve alone takes 1.53 to 1.60 CPU seconds. The postprocessing process peaks at 723 MiB or less. The larger shared assembly peaks at 4,142 MiB or less including probes. Its 1,028 to 1,033 CPU seconds per frequency already include the 12.70 to 12.84 seconds spent forming probe rows. There is no matched peak-memory run with probes disabled.

**Interpretation.** The ordinary electric integral equation admits a numerically fragile current on this discretization. Its interior field violates the physical constraint. This is consistent with contamination by a near-null solution of the electric equation. Three samples cannot locate a continuous pole or separate all sources of discretization error. The result supplies no evidence of a new GRIM code defect. A future coupled calculation should test a formulation that controls interior nonuniqueness and compare its ordinary surface residual, held interior field and return on another drawing. The single root deletion fails as a general remedy.

## Repeat

From the repository root, use the Round 16 Python, NumPy, SciPy, pandas, Matplotlib and C++17 environment.

```bash
bash PO_REVIEW_17/R4/run.sh
```

This rebuilds the shared R6 systems and their reports, reuses the archived R3 controls and writes the R4 data, plots and checks. To audit all saved records without solving again, run `python -B PO_REVIEW_17/R4/check.py`.
