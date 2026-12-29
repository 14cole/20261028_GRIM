# Item 3. When the transverse-frequency rule fails

Commit reviewed `fa05ec33a64eaa92e19c48f14e9de294d378a9a5`. The assumption is documented in GHOST. This experiment measures its consequences. At 10 GHz, on a 5 degree grid spanning 0 through 75 degrees, the worst local error first exceeded 3 dB at 25 degrees for the coated cylinders and at 30 degrees for the filled grooves. The results do not establish any universal safe angle. On a complete circular seam the different contributions can average out or interfere. Replacing the local calculation alone made one channel worse.

## Replay

With the prescribed checkout and venv, run in the directory containing grim, bench, and venv.

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
cd bench/oblique
python reproduce.py
python perimeter.py
```

The first script recomputes the five local examples at higher order. The second replays ring expansion through actual GHOST. For all samples run `python measure.py` and `python run_ring.py`. Run `python check.py`, `python crosscheck.py`, `python shallow.py` and `python margins.py` for controls. The source and case history are in PLAN.md. No new dependencies. No commercial material properties are claimed. In the positive-time convention the representative resin uses relative permittivity 3.4 − 0.034i and permeability 1. The illustrative magnetic absorber uses 6 − 1.5i and 1.6 − 0.45i, both held fixed with frequency.

## Findings

1. **A frequency shift alone can miss a strong material return.** In `tools/GHOST/ghost_backend/assembly/line_expansion.py` lines 190–202 and 782–783, the exact on-grid lookup still gives the wrong local physics for these loads. The following rows compare the actual sampler fed exact broadside inputs to conical solutions. High confidence for this local problem. Values are dimensionless field levels, 20 log10 of the magnitude of A defined below. The reference peak is over all scanned cuts and tilts for that geometry, material and co-polar channel. The last column is 100 times the magnitude of the complex difference divided by peak reference field. A negative error is an underestimate.

| Section and channel | Tilt | Cut | Sampler dB | Reference dB | Error dB | Relative to peak dB | Field error % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Absorber 1 mm on round edge, minus bare exterior TE | 75 | 90 | −23.32 | 3.56 | −26.88 | 0.00 | 100.05 |
| Absorber groove 6 mm TM | 75 | 30 | −39.92 | −14.66 | −25.26 | −12.67 | 22.15 |
| Resin groove 12 mm TM | 75 | 30 | −33.46 | −9.78 | −23.68 | −14.30 | 18.08 |
| Resin 2 mm on round edge TE | 75 | 90 | −13.20 | 6.12 | −19.32 | −0.21 | 93.98 |
| Absorber groove 12 mm TE | 60 | 30 | −0.73 | −16.01 | +15.28 | −25.58 | 26.66 |

The coated circular edge surrogate is a PEC cylinder with a concentric shell, outer radius 5 mm. Groove cuts are angles above the skin. The depth is 2 mm throughout. Widths are 1, 3, 6 and 12 mm. Co-polar errors above 3 dB occurred in 243 of 768 groove, 33 of 128 cylinder, and 67 of 128 cylinder difference samples. Each grid point counts once. These are counts on a deliberate test grid. The maximum conical cross field in a groove was 25.61% of the stronger co-polar peak at 12 mm width with absorber, 75 degree tilt and 60 degree cut. Lines 806–814 and 885–893 rotate diagonal coefficients into radar channels. They have no input for this local coupling. Cylindrical symmetry cancels the exact transverse-backscatter cross terms on the circular edge even when the two fields are coupled inside.

Maximum absolute error in dB across cuts, sizes and polarizations follows. All 1,024 rows are in measurements.csv, including signed complex fields.

| Case | 0° | 15° | 20° | 25° | 30° | 45° | 60° | 75° |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Resin groove | 0 | 0.56 | 1.00 | 1.58 | 2.32 | 5.65 | 15.27 | 23.68 |
| Absorber groove | 0 | 0.86 | 1.64 | 2.64 | 3.74 | 7.17 | 15.28 | 25.26 |
| Resin cylinder | 0 | 0.16 | 0.31 | 0.53 | 0.85 | 2.83 | 7.75 | 19.32 |
| Absorber cylinder | 0 | 1.19 | 2.06 | 3.12 | 4.31 | 6.93 | 4.65 | 15.72 |
| Resin cylinder difference | 0 | 0.74 | 1.42 | 2.40 | 3.76 | 8.98 | 13.97 | 25.18 |
| Absorber cylinder difference | 0 | 0.43 | 0.84 | 1.48 | 2.42 | 8.12 | 17.95 | 26.88 |

2. **Curvature can still defeat a better local calculation.** GHOST `expand_perimeter`, same file lines 795–818, using 512 chords and broadside inputs at every reduced frequency, yielded VV 5.79081 − 0.77808i mm for a 6 mm wide absorber groove around a 12 mm radius PEC cylinder seen perpendicular to its axis. Independent ring mode matching gave 2.97822 − 2.35720i mm. These are positive-time 3D differential amplitudes. The +3.74 dB error was 25.35% of peak field, with the reference 10.50 dB below the peak over radii 12, 30, 60, 120 mm. The same integral with conical coefficients improves VV to +2.39 dB. It worsens HH from −0.19 to −4.10 dB, with the reference 11.02 dB below peak and 10.61% complex error. In the other 14 complete ring cases the original line integral was within 1.84 dB. High confidence in this canonical infinite-cylinder model. The error combines local approximation, curvature, illumination and omitted interactions. Assigning it to the slant correction alone would be unwarranted. See rings.csv, where TM means axial-electric incidence, VV for this ring, and TE means HH.

## What the prototype solves

All scripts use exp(−i omega t) internally, passive materials with positive imaginary parts, and lengths in mm. The stored CSV values use this convention. Conjugate comparisons for the repository. Write u = Ez and v = Z0 Hz, p = kz/k = −sin(tilt), q² = k²(er mr − p²). In each medium both scalars satisfy the transverse Helmholtz equation. The transverse electric field is i k (p grad u − mr zhat × grad v)/q² and the scaled magnetic field is i k (p grad v + er zhat × grad u)/q². For unit projected electric incidence, the common axial factor cos(tilt) divides out, with a minus sign on incident v for TE. Outgoing A multiplies exp(i q0 rho − i pi/4)/sqrt(2 pi q0 rho) in air. The broadside positive-time electric-line coefficient is 2i conjugate(A). The conical receiver reverses the transverse wave vector and preserves kz. A truly monostatic receiver would also reverse kz. Thus this matrix supplies a local approximation in a finite line model. Its antisymmetric off-diagonal terms are not a prediction of monostatic VH.

* **Coated cylinder.** Match both axial and both tangential fields independently for each azimuthal order. The metal fixes u and the radial derivative of v to zero at the inner radius. The implementation eliminates shell amplitudes analytically. A separate direct six-unknown trace system in crosscheck.py reproduces selected extrema within 6e−15 absolute field.
* **Rectangular groove.** On the opening in an infinite PEC plane expand U = u in normalized sines and V = v in cosines. In the material the normal derivatives use alpha cot(alpha h) and −alpha tan(alpha h) with alpha² = q² − (n pi / width)². Air sees the intact reflected wave plus fields from U and W, the air normal derivative of v. The half-space map R from derivative to value has kernel −i H0(1)(q0 distance)/2. The inverse symbol gives the derivative map D on zero-extended sines by integration by parts. Put a = q0²/q², c = (a−1)p. Continuity gives W = a mr v_y + c U_x and air u_y = a er u_y − c V_x using material derivatives on the right. The two incident polarizations share the matrix. The off-diagonal blocks disappear for air or zero tilt. A separate Fourier-contour evaluation of R and D converges to within 1.84e−6 absolute field at the selected cases, holding the cavity expansion fixed.
* **Ring.** The reference solves the three-dimensional field difference from a smooth infinite PEC cylinder using harmonic orders around the cylinder, continuous axial Fourier waves outside, and standing axial waves between the groove sidewalls. It matches tangential H against the intact-cylinder forcing for unknown aperture Ez and Ephi. In the annulus, scaled modified Bessel functions enforce the PEC floor. The exterior Fourier integral passes below the positive air branch point. A stationary-phase evaluation of the far field at zero axial wave number gives the broadside amplitude. The separate lit half-circle line integral uses the straight-groove matrix at each tilt. Its reduced-frequency result agrees with the 512-chord GHOST replay within 0.001 dB.

## Controls and limits

* Increasing groove modes 40 to 80 and 80 to 160 changed co-polar levels by at most 0.061 and 0.025 dB respectively. The selected 320-mode extrema differed from their 160-mode reference by at most 0.0049 dB. Three near-threshold cases stayed inside 3 dB at order 320. Doubling quadrature changed a selected matrix by less than 8e−14 absolute. Cylinder orders 12, 20 and 32 agreed within 1e−12 dB.
* The plane-wave radiation integral and forward extinction agree within 5e−13 in lossless checks. This control caught an error in the first draft of the overlap integrals before sampling. Air-filled groove and invisible-shell checks matched reduced-frequency and bare PEC solutions within 2e−15 absolute. As an air groove shrank, error against the flat translation limit fell from 4.42% to 0.30%. Removing interface coupling at 65 degrees changed groove and cylinder co-polar levels by 10.82 and 5.82 dB. A 1% coupling fault is also tested against the direct cylinder system.
* Ring changes from 10 to 20 to 40 aperture modes stayed below 0.057 then 0.025 dB, and changing contour, tail, quadrature and azimuthal cutoff together changed levels by less than 0.00005 dB. Increasing the selected absorber case to 80 modes changed VV and HH by less than 0.012 dB. For a shallow air recess, the zero axial Fourier component tends to width times the negative radial derivative of the bare PEC cylinder field. Relative errors fell from 1.18% to 0.012% for VV and from 6.77% to 1.06% for HH. Over these radii the flat stationary-phase estimate is within 1.42 dB but does not converge monotonically, so it supplies no error bound.

## Proposal and scope

Keep the coupled solver experimental. First save research tables alongside a few known geometries for replay on curved seams, subject to owner approval. A proposed record needs actual frequency, signed kz/k, cut angle, four complex outgoing-by-incident entries, basis signs and handedness, phase origin, time sign, normalization, and validity or convergence metadata. Distinguish conical from monostatic geometry explicitly. With M signed slants and dense sampling this costs about 2M times the current two-channel data, plus extra factorizations. A symmetry reduction needs a sign and reciprocity test. There is no demonstrated general gain for a changed Assembly default.

Not checked here are finite host ends, a true wedge edge, arbitrary cross sections, segmented or dispersive fill, below-band clipping, frequency interpolation away from nodes, a second full-vector 3D solver, and oblique illumination of the complete ring. The measurements deliberately isolate the local rule and a broadside ring. The two local solvers are specialized prototypes, with no general geometry parser or production integration.
