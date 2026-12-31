# R1 · Independent magnetic formulation on the same faceted hull

**The magnetic equation on the same facets does not reproduce the 14.67 dB jump, but its absolute errors are too large to certify the 10 GHz wall.**

[10 GHz total](total0.png) · [Offset total](total1.png) · [10 GHz orders ±6](pair0.png) · [Offset orders ±6](pair1.png) · [Sphere](sphere.png)

Run `bash PO_REVIEW_14/R1/run.sh` from the review checkout. For saved results use `python -B PO_REVIEW_14/R1/check.py`. Codex built the independent Cartesian magnetic solver outside GRIM. It reads the earlier panel coordinates and imports no GRIM or GHOST solver code. It shares neither the smooth magnetic ring kernels nor the polygonal electric current basis, quadrature, drive or receiving routines.

## Test

Use the actual closed [Round 13 wall](../../PO_REVIEW_13/R9) without fins, 96 × 8 inches, perfect conductor, 10 inch tail taper, 24 inch tangent ogive, aft phase origin and nose along +z. The center and the previously selected 28 kHz offset use identical physical panels. Azimuth increases from +x toward +y at 0° through 355° by 5°. Elevations are −60°, 0° and +60° above the waterline, VV and HH. The polygon has 96 identical sectors. Three sampled azimuths 0°, 5° and 10° span the distinct phases of the sampled grid because 15° is four sectors. The 432 entries include the repeats. The perfectly round controls have just six distinct responses at each frequency.

Use the smooth combined GHOST result as the nominal reference and the electric equation on the same 1,019 intervals for the spread. [Round 13 R9](../../PO_REVIEW_13/R9) supplies both sets and the faceted electric result Q346. The depth is below the largest smooth level across elevations at fixed polarization, quantity and frequency. Errors subtract the nominal reference. A miss requires an absolute difference over 3 dB before rounding. Q346 and the magnetic calculations are compared with the same reference. They solve on a polygon inscribed in the smooth wall. The smooth spread cannot bound the difference between those physical shapes. There are no measurements.

## Independent equation

With the time sign exp(+iωt), free space impedance normalized to one and G = exp(−ikR)/(4πR), solve the exterior magnetic integral equation for J on a closed conductor. Here d points toward the observer, e is the incident and receiving polarization and n points outward.

```
J / 2 − n × PV ∫ ∇G × J′ dS′ = n × (−d × e) exp(ik d·x)
F = −ik/(4π) ∫ (e·J) exp(ik d·x) dS
```

The [integrator](facets.cpp) collocates the equation at the parametric midpoint of each planar trapezoid. It evaluates the Cartesian vector kernel directly. Each facet has unit tangents along the azimuthal chord and central meridian. The self principal value is zero on a plane. The half jump is included separately. A near source is bisected along its longer dimension until the center separation exceeds a size threshold. Integrate the resulting patches with seven Gauss nodes per direction, three on distant faces. Receive with five. The integration check raises the first two orders to nine and four.

[The solver](solve.py) Fourier transforms complete physical interaction rows, solves 49 complex systems and evaluates both signs of every paired order by reflection. The total sums all 96 amplitudes before computing 10 log₁₀(4π |F|²). The separate ±6 plots use only that pair's complex sum. Its dBsm value is a diagnostic contribution.

- **P0** has two constant tangential current components per panel.
- **P2** uses the same unknowns, interpolating each component quadratically through neighboring midpoints in angle and meridian. Meridian stencils stop at the disk, taper, cylinder and ogive joins. The two primary runs use the same 871 × 96 physical panels and 167,232 current unknowns. Q346 uses 167,136 flux unknowns.
- **P2 rim** successively halves the cells on both sides of the disk rim and taper shoulder, plus the final nose cell, six times. It subdivides existing planes without changing the surface. This gives 901 × 96 panels and 172,992 unknowns.

[Levels and differences](levels.csv.gz) · [0° cuts](cuts.csv) · [By depth](depth.csv) · [Counts](counts.csv) · [Frequency changes](steps.csv.gz) · [Sensitivity](sensitivity.csv) · [By angular order](by_order.csv) · [Time and memory](resources.csv)

## Independent checks

A direct 576-unknown dense solve on a 24 × 12 faceted sphere reproduces the cyclic calculation within 4.18 × 10⁻¹⁴ in relative amplitude norm. Compare a 101.6 mm radius PEC sphere centered at z = 83 mm with the [analytic spherical Bessel series](../../PO_REVIEW_11/R1/metrics.py) through orders 55 and 80. The two truncations agree within 10⁻¹⁴ m. With 48, 96 and 144 meridian cells and twice as many azimuthal cells, the worst level differences fall from 3.383 to 0.722 to 0.194 dB. Misses fall from 144 to zero to zero of 432. At 0°/−60° HH the finest result is −15.120 dBsm against −14.956 (−0.164 dB, 0 dB down). This exercises the incident and receiving signs, absolute normalization and closed solve on a known target. It does not bound the error on the long hull.

## Results

|Calculation|Largest total step over 28 kHz|Misses / 432 at 10 GHz|Misses / 432 at offset|10 GHz CPU s / peak MiB|
|---|---:|---:|---:|---:|
|Q346 electric|14.670 dB|72|216|191.80 / 1,306|
|P0 magnetic|0.086 dB|288|288|58.79 / 694|
|P2 magnetic|0.040 dB|216|216|83.29 / 671|
|P2 rim|0.227 dB|216|216|91.36 / 693|

At azimuth 0° the following table gives the smooth nominal, depth, two-control spread, and magnetic level with signed error. All levels are dBsm and all differences are dB.

|MHz|Look|Smooth|Depth|Spread|P2 (error)|P2 rim (error)|
|---:|---|---:|---:|---:|---:|---:|
|10000|+60° VV|−32.673|50.314|0.026|−15.090 (+17.583)|−15.349 (+17.324)|
|10000|+60° HH|−47.018|64.667|0.123|−33.681 (+13.337)|−40.762 (+6.256)|
|10000.028|+60° VV|−32.707|50.347|0.059|−15.123 (+17.583)|−15.391 (+17.316)|
|10000.028|+60° HH|−47.014|64.663|0.122|−33.654 (+13.360)|−40.535 (+6.479)|

At both frequencies P2 and the rim calculation miss 72 samples in each of the 40–50, 50–60 and 60–70 dB groups. P0 also misses the second 72 in the 40–50 group. All 144 broadside samples pass. Switching from P0 to P2 gains one distinct channel for 24.50 more CPU seconds at the center. P2 still loses 144 passes relative to Q346 there. At the offset P2 and Q346 miss the same number of samples. Extra rim cells gain no passes and change one weak level by 7.081 dB. Increasing quadrature on the ordinary P2 grid adds 29.46 CPU seconds, changes a total by at most 0.00185 dB and a ±6 level by at most 0.00050 dB, and gains no passes.

The largest ±6 level changes across frequencies are 21.653 dB for Q346 and 0.1314 dB for P2. P2 still has an absolute ±6 error of 10.249 dB at the center. These independent magnetic runs and the smooth controls give no support for a physical jump of the observed size. They also show why a stable result under a small frequency change cannot establish accuracy. Both the integral equation and representation of current changed in this comparison.
