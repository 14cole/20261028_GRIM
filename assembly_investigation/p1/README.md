# Assembly investigation, Part 1

Tested GRIM 86a884201a89e25cbbef3b55376a9099884b41f6. No modifications to GRIM. This directory holds two independent numerical experiments made for this review. They test the fixed-in-place 3D difference route. Neither uses the automatic ring detector, the line expansion or a flat-skin point library.

## Reproduce

Use the repository requirements and run from this directory. To replay only the GRIM builds, run the last two lines with the saved arrays. To regenerate, move the saved cache directory aside first. The separate environment for generating the off-axis fields is described in [CLUSTER.md](CLUSTER.md). Run coarse_plot.py after coarse.py with the GRIM requirements.

```sh
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
g++ -O3 -ffast-math -shared -fPIC kernel.cpp -o kernel.so
python modal.py
python generate.py
python cuts.py
python patch.py
python recheck.py
python fixed.py
python compare.py
```

The adapter writes separate coherent GRIM inputs with raw complex amplitudes, runs Vehicle.build and reads back the saved complex sum and power. It asserts agreement within 1e-10 m in complex square-root RCS with the independent arithmetic. VH is a placeholder excluded from scoring. All predictions except the three path diagnostics and the separate coarse-order sweep pass through Assembly. The clean body is included exactly once.

## Data dictionary

Each look is one frequency, azimuth and co-polarization at zero elevation. The reference is the coupled fine solution. Errors are prediction minus reference in dB. Depth is positive below the peak at that polarization and frequency within the sampled sweep. A look is judged if reference and prediction each move less than 0.5 dB on refinement and the alternate reference passes when available. The two sphere-cluster reference check columns repeat the same order change. A pass is absolute error at most 3 dB. No floors or power averaging enter the scores. The CSV columns identify any exclusions. See summary.csv for counts including +y within 30 degrees and the top 20 dB. The nose sector is a directional label only for the cluster.

* tube0.0 and tube0.35 contain the bare and impedance cases. From full-body fields C (clean), A, B and AB (both), separate = C + (A − C) + (B − C). OmitA and omitB are single-feature controls. The missing complex interaction is AB − A − B + C. This is exact inclusion-exclusion and includes all changes to the body currents.
* cuts uses 2 GHz PEC. The two slots are kept together. A new cylinder ends in radius 3 hemispheres whose tangent planes are the stated number of wavelengths beyond the slot centers in each direction. At 1.5 wavelengths the aft cap reaches y = −31.85 in. The local difference AB′ − C′ is added to C.
* mixed uses 4.5 GHz PEC. The local columns follow the preceding construction. The mixed columns keep the full-length single-feature solves and add only AB′ − A′ − B′ + C′ from the short body. This costs four extra solves per length. Using AB directly would answer the original question at less total work if it fits.
* cluster and cluster_z contain the bare and impedance off-axis cases. Isolated sums four free spheres, a deliberately poor control. Separate keeps the body in each difference. Group12 solves 1 and 2 together with the body and treats 3 separately. Other pairs rotate these roles. Allpairs adds each pair interaction once to separate. The remaining complex residual requires all three pods. Bistar, two and three selectively remove scattering paths as defined in CLUSTER.md. Do not add dB errors from these alternative models.
* coarse_looks and coarse_summary compare truncations of one whole-cluster solve to the fine coupled solution. The cost of a single dense complex matrix does not include workspace or field arrays.

## Meridian reference

The 60 in body has radius 3 in, a flat base at −30 with a 0.45 in rim fillet, tangent ogive starting at +14 and spherical 0.3 in tip ending at +30. The 0.25 in wide, 0.5 in deep rectangular rings have 0.055 in corner fillets. A is at −20 and B at −18. The second ring is an intentional interaction test. There are no doors, longitudinal slot or fasteners. Rotational symmetry makes the −90 to +90 sweep sufficient, including both axial looks. A 1 degree grid can miss narrow peaks and nulls.

I used the method of fundamental solutions with magnetic dipole rings inside the conductor. The outgoing free-space Maxwell kernel is projected on the two meridian tangents and integrated by composite Gauss quadrature in relative azimuth. Independent Fourier modes solve the boundary equation for all incident directions. The transverse far field is summed with the reciprocal plane-wave factors. The scalar boundary is E tangential = Z n × H with H scaled by free-space impedance. Z is 0 or 0.35 real on every exposed face. Conjugation converts the internal negative time sign to the file convention. This is an ideal boundary, with no finite thickness or transmission through the body.

I checked both polarizations against a separate spherical Bessel backscatter series in modal.py. I also changed the meridian density from level 1.45 to 1.85, quadrature order from 12 to 16 and Fourier margin from 7 to 10 above ceil(ka). At the quarter-wavelength cut the 1.85 boundary check rose to 0.131. I retained that record and used 2.05 instead. recheck.py uses density 1.63, a 15% smaller source offset, order 18 and margin 9 on AB. Interior-source systems can be ill-conditioned, especially near the axis at high order. SciPy reports warnings. The cross-checks test observable stability, without certifying the currents or a rigorous error bound. The first electric dipole discretization failed the residual check and was discarded.

In cost.csv, case names give GHz, normalized impedance, refinement and configuration, or the cut length in wavelengths, configuration and refinement. Check RMS is a sampled, unweighted tangential boundary residual relative to unit incident field on a shifted meridian grid, maximized over incident looks. Worker RSS is a cumulative Linux high-water mark. Timings include validation and may overlap with other workers. The maximum mode is inclusive, and a mode has two unknowns per source ring. The solver stores multiple matrices during validation. These costs cannot be scaled directly to arbitrary triangulated vehicles.
