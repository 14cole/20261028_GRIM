# Whole-surface interior equations

## Surface and observations

Codex built the external quadrilateral electric-field reference, interior field operator, compact direct control, and postprocessing outside GRIM. The interior trials do not call PO or the GHOST option. This is a numerical sensitivity study with no bound on error relative to a measured vehicle.

The 96 × 8 inch PEC hull has a 10 inch aft taper and a 24 inch tangent ogive. Four attached fins repeat at 90° intervals. Their roots extend from 50.8 to 203.2 mm aft-to-forward, each occupying 3.75° around the hull. Drawing A starts at 12° with 76.2 mm span and 5 mm tip thickness. B starts at 19°, with 93.13 mm span, a 4 mm tip, 5.29 mm tangential tip offset and tip stations 12.7–114.3 mm. See the [drawings](../../PO_REVIEW_9/R1/mesh.py) and [second geometry check](../../PO_REVIEW_13/R5/drawing.py).

|Mesh|Wall intervals × sectors|Chord × span × thickness|Physical quadrilaterals|Flux unknowns|Shared root edges|
|---|---:|---:|---:|---:|---:|
|F871|871 × 96|32 × 16 × 1|87,840|175,584|264|
|S24|871 × 96|32 × 24 × 1|89,952|179,808|264|

The bare wall has 83,616 cells. Remove four footprints of 32 cells and close each opening with a fin. Assemble all wall, fin, root and mutual interactions. The 66 signed fluxes along each opening share a single value between the wall and the fin. Auxiliary fluxes on the filled footprints vanish through exact constraints. Every trial retains all 96 angular orders. The fourfold reduction of the connected vehicle is exact for these identical arms. Only the wall to arm matrix uses low-rank compression, with fresh random test vectors for each signed order. The [streamed assembly](../../PO_REVIEW_12/R1/stream.py) and [uncompressed small control](interior.py) share quadrature kernels.

Q346 means orders 3, 4 and 6 for far, near and singular matrix pairs. Q246 lowers only the far order to 2. Incident and reciprocal wave order is 4. The nominal frequency is 10 GHz. The stress frequency is 10.000028 GHz. The nose points along +z. Azimuth goes from +x toward +y at 0°, 5°, …, 355°. Elevations are −60°, 0° and +60° from the waterline. Including VV and HH gives 432 levels for 108 distinct incident columns. Quarter turns repeat the solutions. Use 10 log₁₀(4π|F|²) in dBsm. Subtract the comparator level. Depth is below the comparator's peak in the same elevation and polarization cut. An absolute difference strictly over 3 dB counts even at a null.

## Interior test

Set the incident electric amplitude to unity. Inside a closed perfect conductor the total electric field should vanish. Test this at independent sites with [the interior kernel](../../PO_REVIEW_14/R5/inside.cpp) and the same mapped current basis as the surface equations. Use the 24 radial and axial positions of [Round 14 R5](../../PO_REVIEW_14/R5), eight at 59% of local radius and sixteen at 78%. At each ring take an angular pair separated by 15° and repeat it every quarter turn. The first angle advances by 137.50776405° between rings, reduced modulo 90° starting at 12°. The 192 sites are sparser around the wall than in the bare experiment, which used 96 samples per ring. There is no compensation for sample density in the weight.

Reserve 31 other axial stations at 47% radius and one site per quarter, giving 124 independent wall sites. At 3/8 and 3/4 span, take the midpoints between opposite fin skins at 1/4, 1/2 and 3/4 chord on every arm. These 24 sites do not enter the main fit. Each site measures three components. The wall samples use fifth-order product integration checked against a seventh-order dyadic evaluation at seven stations. For a site inside a thin fin use order 16 on that arm, checked by a separate order 22 dyadic integration. The other arms and wall use order 5. Integration and linear residual checks are internal consistency tests. They cannot bound the surface discretization error.

## Solve

Write Zx = b for the physical surface equations and Hx = g for the added equations. The latter set the scattered contribution against the incident field. D is real diagonal. Each entry adds half the length of the mean tangent along the basis direction on each of the two adjacent panels, including at root edges. Use the physical units of the [original reference](../../PO_REVIEW_9/R1). For each incident wave solve

```
minimize   ‖D⁻¹(Zx − b)‖² + λ² ‖Hx − g‖²
x₀ = Z⁻¹b                  W = H Z⁻¹ D
c  = (W Wᴴ + I / λ²)⁻¹ (g − Hx₀)
x  = x₀ + Z⁻¹ D Wᴴ c
F  = −bᵀx / (4π)
```

For λ = 0 use the original solution. For positive weights the physical surface equations become a least squares objective. The topology and the constraints on the filled footprint remain exact. In particular, an improved internal field can coexist with a worse boundary residual.

The complex symmetric electric operator gives Wᵀ = D Z⁻¹ Hᵀ. Solve with the existing factors for the incident waves, interior loads, held loads and 66 root observations on one arm. Use the four arm sectors to account for every rotated copy. Opposite signed wall modes share a factorization via transpose. A reciprocal field product uses a transpose. The Gram matrix uses a conjugate transpose. After eliminating each pair of signed orders, recycle the corresponding cross block on disk for the response columns. A second pass accumulates the Gram matrix and the fields. With the four-copy Fourier coefficients normalized by 4 the sector equations contain I/(4λ²). The small dense solves use LU with residual checks.

The five main trials are the ordinary equation, weights 0.1, 1 and 10 at all 192 sites, and weight 1 using just the first site in each quarter on every ring (96 sites). Weight 1 on all sites is the primary comparison. The results preserve the complex amplitudes, the complete root vectors, per-look RMS residuals and solver diagnostics. Interior RMS divides the squared magnitude sum by three times the number of sites, then takes the square root. Surface RMS uses the number of physical fluxes. Means in the residual tables average these per-look RMS values. The half-density trial reports its interior RMS on all 192 sites.

## Algebra check

The compact case uses a short closed control at 10 GHz, 624 panels, 1,152 physical edges and 24 shared root edges. Renumber the actual physical edges from the surface, assemble directly and solve the tall least squares system by QR for all five settings. Relative discrepancies in aggregate norms were 4.29 × 10⁻¹⁴ for complex return, 4.99 × 10⁻¹⁴ for root currents and 2.66 × 10⁻¹⁴ for the squared scaled surface residuals. The two interior RMS checks were within 1.33 × 10⁻¹⁴. The very coarse compact mesh checks the reduction, continuity and weights. It supplies no full-size accuracy claim.
