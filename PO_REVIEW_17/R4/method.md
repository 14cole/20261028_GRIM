# How the interior test works

[Physical rows](probe17.cpp) · [End elimination](probe17.py) · [Root drive](fields17.py) · [Verification](verify17.py) · [Analysis](analysis17.py) · [Plots](plots17.py)

## What is held fixed

Codex built the coupled solver and the whole-surface numerical controls outside GRIM. Both solve an electric field integral equation for a closed perfect conductor in free space. The physical total electric field inside is zero. A nonzero sampled field measures inconsistency with that condition. The units below are relative to an incident plane wave of amplitude one before symmetry projection. A small sample residual cannot certify the field between sites or the return outside.

Use [drawing A](../../PO_REVIEW_16/R1/method.md) with its original aft taper, 96 inches long and 8 inches wide. The nose points along +z from the aft closure. Four 76.2 mm span fins repeat at 90° intervals starting at 12°. The wall reaches radius 101.6 mm at z = 254 mm from an aft radius two thirds as large. All three solves have 13,104 triangles on the z = 38.1 to 215.9 mm band. The fins have 18 chord, 12 span and three thickness cells. GHOST supplies 733 meridian intervals on the two round ends through orders ±40. The [R6 solver](../R6) couples the ends and band in both directions. This differs from the PO tab's GHOST option.

T8 uses diagonal currents and groups the fixed span cells in widths 1, 1, 2, 2, 2, 2, 1, 1. T8c uses 2, 2, 1, 1, 1, 1, 2, 2. T12 releases every span tie. L12 and G12 change the local current basis at full span resolution. The projected currents live in the same 19,752 fine edge coordinates. The invariant sector alone has 4,938 fine coordinates and 2,760 free coordinates for T8. The surface operator uses the higher [Round 16 integration](../../PO_REVIEW_16/R6). The two additional integration orders below vary only the interior field evaluation.

The [R3 controls](../R3/method.md) use a separate whole-surface grid with 96 angular orders, 871 meridian intervals, 32 chord, 16 span and one thickness cell, 87,840 quadrilaterals and 175,584 fluxes. F871 solves the ordinary surface equation. W1 also fits the interior electric equations at 192 body sites with weight one. We hold back every evaluation site from that fit. No coupled solution uses any interior site as an equation. These are checks on this drawing only.

## How a physical point is evaluated

Use the 31 held body sites and six fin sites of [Round 15](../../PO_REVIEW_15/R5) in the first arm, plus their three rotated copies. [Coordinates and minimum clearances](sites.csv) are in meters and millimeters respectively. Test inclusion by horizontal ray crossings of the actual carrier triangles and piecewise-linear end profiles. Check distance to triangles by face and edge projections and to each round end by meridian projection. The smallest distances are 24.876 mm on the body and 2.526 mm inside a fin.

Rotate all vector components back to the first local frame. Their four-arm mean is the physical contribution of the invariant sector. R3 stores these local components for each arm. For the coupled solve use sector zero directly. The incident field at position x is the mean of e exp(i k d · x) over four quarter-turn copies of the direction d and polarization e together. Independently rotate the probes and the vector readout with a fixed illumination and require agreement. VV and HH use unit vectors in the directions of increasing polar angle and increasing azimuth, respectively.

Use G = exp(−i k r)/(4πr) and absorb i k η into the current J. Each interior row maps that normalized current to

    H J = ∫ [ G J + (∇G) divₛ(J) / k² ] dS
    E_total = E_incident − H J.

The gradient acts at the observation point. Signed edge fluxes on triangles use the same outward convention as the surface equation. Integrate triangular currents and their constant divergences by product Gauss rules after mapping a square to a triangle. Use orders 5 and 15 for far and close triangles, then 8 and 26. Close means within four times the largest vertex distance from the triangle center. Integrate the round-end hats with four Gauss points per segment and 160 angles per ring, then seven and 256. End modes multiply exp(i m φ), with m = 0, ±4, …, ±40. The azimuthal derivative uses +i m.

For the coupled current I in the band and a signed order m, let P map I to the two end traces. Each edge contributes its normal flux times exp(−i m φ_center) sinc(m Δφ/2)/(2πρ), with sinc(t) = sin(t)/t. The upper seam takes a minus sign, the lower a plus. P includes the invariant-sector basis map. Let Qₑ lift the free end currents, Aₑ be the reduced end operator, bₑ the incident right hand side with angular phase, and Cₑ the band drive including traces. With B for the band rows and Fₘ for the end rows,

    Jₑ = Qₑ Aₑ⁻¹ (bₑ − Cₑ I) + P I
    W = Σ Fₘ Qₑ Aₑ⁻¹ bₑ
    H = B + Σ (Fₘ P − Fₘ Qₑ Aₑ⁻¹ Cₑ)
    E_total = E_incident − W − H I.

The sums include both round ends at every signed order. Solve for the observation rows by transposition, reusing R6's LU factors. At each frequency and each of 21 signed orders, also solve the forward equation with a seeded complex input and a plane wave, including both seams. Check against the assembled adjoint action. The archives retain both integration orders and the fine band and end responses separately.

The [source checks](sources.csv) evaluate the band and combined round ends at the same solved currents. Compare the actual signed residual to omitting each part and to reversing both scattered contributions. These controls change only the observation operation. Removing a physical surface would change the solution. The in_phase column gives the real part of the normalized complex inner product between the two contributions before addition.

## Checks independent of the vehicle solution

1. [Cartesian dyadic test](validate_rows.py). At 10 GHz, test 17 complete two-triangle basis functions on the wall, roots and fins and 12 round nodal hats in each tangential direction at m = −40, −12, −4, 0, 4, 12, 40. At ten actual sites evaluate (1 + ∇∇/k²)G on the current directly, avoiding the explicit surface divergence. Use reversed triangle coordinates at 36 × 36 points and ten points per meridian interval times 512 shifted angles per ring. Compare the complex fields per support. A single open half-basis would require a boundary term in this identity.
2. [Split-sphere test](sphere.py). Prescribe a smooth current on a sphere of radius a = 101.6 mm at 10 GHz. Write Y = sin⁴θ exp(i m φ) with m = ±4 and J = ∇Ω Y × r̂. This surface current is divergence-free. Every Cartesian component remains a spherical harmonic of degree four because the angular momentum operator preserves degree. The outgoing Green function expansion then gives the exact interior H J at radius r as −i k a² h₄⁽²⁾(ka) j₄(kr) J(θ,φ). Use eight interior observation points. Discretize the middle third in polar angle by triangles and both caps by round-end hats. Edge flux is a times the difference of Y along an outward-oriented edge. Transfer the two seam fluxes with the same signed, piecewise constant rule and check the sinc² factor. Double both the meridian and azimuth counts at each step. The test checks absolute scale, phases and the contributions of all three surface pieces. It prescribes the current, so it cannot validate the solution of the surface equation.

## Excite the old root pattern independently

The [Round 16 integration comparison](../../PO_REVIEW_16/R6) changed the quadrature on the original T8 space at 10 GHz. Reconstruct its leading left singular vector u using changes in the 168 signed root fluxes at 0°, 10°, …, 80° with all elevations and polarizations. The remaining 54 columns at 5°, 15°, …, 85° did not enter this fit. A fixed phase choice for u cancels from the predictions.

Let R extract the 168 physical root fluxes from the invariant sector, signed outward from each fin to the wall. Check the result against the independent quarter-turn average of the four-sector root solution. Let Q lift free T8 coordinates on this sector to fine currents. Q is real here. Use the reduced system A = Qᵀ Z Q and plane-wave drives D in fine coordinates after eliminating the ends. At each frequency solve a new right hand side constructed entirely from the old root direction,

    g = (uᴴ R Q)ᵀ
    a = A⁻¹ g
    β = 1 / (gᵀ a)
    p = Q a β
    q = uᴴ R I.

Here p is a vector and q has one complex coefficient per illumination. Verify uᴴ R p = 1. Check the transposed solve separately and verify pᵀ D ≈ β q by reciprocity. The source uses an ordinary transpose after forming the root functional. A second conjugation would change the source. Compare this response with the [R6 weakest singular direction](../R6) on the same fine edge coordinates, on the roots and in physical space. Alignment means |xᴴy|/(‖x‖ ‖y‖). Singular values depend on coordinate scaling.

The [physical surface comparison](surface.py) reconstructs the affine current density on each actual triangle. Integrate its squared vector magnitude exactly at the three barycentric permutations of (2/3, 1/6, 1/6). Independently integrate by the triangle's second central moment. Use these area weights also for the complex inner product comparing directions. The [partition](surface.csv) separates the wall triangles touching a signed junction edge, the remaining wall, the first span strip on the fins, the other 11 strips, and the tip caps. Fractions refer only to the triangular band. Both round ends still contribute to the probe fields. The ratio of local to whole-band RMS current density is the square root of the squared norm fraction divided by the area fraction. For body_per_density and fin_per_density divide the interior Cartesian RMS by the band RMS of η times physical current density. These are spatial current statistics with no interpretation as radiated power.

For a frequency step from i to j test the frozen complex prediction

    ΔE_pred = − (H p)_10GHz (qⱼ − qᵢ).

Use observed q values at each endpoint. No interior value or return enters the prediction. This tests transfer from a current change to an interior change. It does not predict the new current. Test the same spatial vector on T8c, T12, L12 and G12 and keep both the absolute and relative errors. A large relative error on a tiny change can be unimportant.

The separate **T8 zero** diagnostic asks what happens if one exactly cancels this root functional at each frequency by subtracting p q from the invariant T8 current. Use the frequency-specific response here. Keep the other sectors unchanged. The interior field gains (H p) q and the full complex return gains (pᵀ D) q / (4π), pointwise in the columns. This modifies the original equations by a known source. It can remove a genuine part of the current and has no accuracy guarantee. No field or level is refitted.

## Interpreting the files

- The [low](low.npz), [center](center.npz) and [high](high.npz) archives hold the signed probe fields for 108 distinct incidence columns. The first index of each method's E is integration order, coarse then fine, followed by 111 xyz components and the 108 columns. Root and interior transfers are Rp and Hp. Fields are normalized to the incident amplitude. RMS divides by the number of Cartesian components before taking the square root. The global RMS pools all columns, and the mean RMS averages per-column RMS values.
- [Levels](levels.csv.gz) repeat complete scalar returns every quarter turn for 432 samples per frequency and method. Azimuth is +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline. VV precedes HH within a look. A return F in meters gives 10 log₁₀(4π |F|²) dBsm. Difference is method minus F871. Depth uses the F871 peak in the same elevation and polarization cut. Count absolute differences strictly above 3 dB at every level. Gains and losses are crossings relative to T8 with the same comparator. W1 columns use W1 as comparator. The five-level range covers the R3 ordinary solution and four body-fit prescriptions. The [older eight-control range](../../PO_REVIEW_16/R1/levels.csv.gz) exists at 10 GHz only. The ranges measure numerical sensitivity with no measured absolute bound.
- [Pointwise residuals](probes.csv.gz) and [frequency-step residuals](transfer.csv.gz) keep 108 distinct columns. The latter report complex-vector differences before taking norms. The angle split applies to root-direction selection. The physical sites are separate from all body-fit sites.
- [Checks](checks.csv) report relative norms except for unit_root and columns ending in _abs, which are absolute checks. [Timings](timing.csv) use one thread per process. The end reduction time already includes the probe rows. Fields and the extra root drive are postprocessing after the R6 solves. Memory uses the largest process peak, including mapped files. Concurrent jobs affected elapsed times. Plotting and final archive compression are excluded.
