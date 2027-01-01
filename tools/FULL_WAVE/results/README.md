# Evidence for review

Start with the [coverage table](../SUPPORT.md) and the [method and conventions](../METHOD.md). The [work log](../LOG.md) records decisions in run order. Use the commands in the reports to regenerate individual results from tools/FULL_WAVE.

A series or controlled independent calculation can reveal physical error. An experimental measurement also contains target, material and range uncertainties. A change between two meshes measures sensitivity. A field comparison on the same mesh isolates the algorithm, and a matrix comparison alone has no direct dB interpretation. Earlier experiments include rejected methods and earlier code revisions.

Prior to the [release grid investigation](../LOG.md#trace-the-surface-before-changing-production-meshes), the remesher used NumPy quicksort for equal priorities. For historical replays use the solver at `8b6d03e` on the original CPU dispatch path. To repeat a single `checks.measure` call with the old ordering, run `checks.legacy_measure` with the same arguments. For the preselection mesh defaults in older reports, use `fin_refine=false` or the solver at `7a51516`. The rim controls and isolated comparison name their choices explicitly. Compare the actual unknown count, factor choice, precision and symmetry group in each raw record before interpreting a timing difference.

## External controls and the comparison solver

* [Four original drawings, one missing fin and one physical layer](VEHICLES.md) — Four review drawings, missing-fin grids and physical dielectric layer at an absolute floor.
* [Windows reverse order trial](WINDOWS_REPEAT.md) — Repeat four-core Windows assembly benchmark in reverse order.
* [Windows comparison on a single runner](WINDOWS.md) — Same-runner Windows wall time, process peak and retained cross-platform fields.
* [Retiming the public settings after optimization](DELIVERY.md) — Final public solver and all three external defaults at matched accuracy.
* [Do intermediate meshes match the independent implementations?](INTERMEDIATE.md) — Single-grid edge and grading changes on bare and loaded fins at 1.5 GHz.
* [Offline check of the headline comparisons](ACCEPTANCE.md) — Rescore the main comparisons offline from retained complex amplitudes.
* [Four-channel holdouts](BLIND.md) — Held-out shape and material tests with independent controls.
* [An independent reference for the dielectric annulus](ANNULUS.md) — An off-axis magnetic ring by auxiliary dipoles and a modal Müller equation.
* [All four polarizations on the supplied round-body angles](FAMILY_ANGLE.md) — All four channels at original fixture angles with independently refined meridians.
* [Carry the round-body extrapolation over to narrow slots](ROUND_CHANGE.md) — Apply the selected second-order field formula to resonant slots.
* [End-to-end test of the smooth PEC correction](RING_CUT.md) — Recompute weak returns with the public two-grid circular option.
* [Weak-return checks on the full supplied angle grid](FAMILY_CHANGE.md) — Coherent extrapolation and missed warnings in the noncoplanar returns.
* [Supplied sphere, can, disk and spindle](FAMILY.md) — Sphere series, round-body controls and the external dense solver.
* [Cross-check with Bempp-cl](BEMPP.md) — Independent 3-D quadrature on folded sheets and nonmagnetic or magnetic bricks.
* [A folded PEC sheet and a bistatic minimum](FOLD_GRID.md) — Two graded mesh sequences at a folded sheet bistatic minimum.
* [Austin RCS Benchmark Suite](AUSTIN.md) — Published computations and measured RCS, separated by source.
* [How much geometry could be missing between input vertices?](CHORD.md) — Curvature between straight input vertices compared to analytic surfaces and aircraft.
* [How much does the supplied aircraft shape matter?](AIRFRAME.md) — Geometry sensitivity with fixed aircraft connectivity and finer source surfaces.
* [Can one mesh comparison warn about a missed null?](CALIBRATION.md) — Choosing a local warning rule on round bodies.
* [Checking the calibrated warning on different bodies](WARNINGS.md) — Testing the preselected warning on other geometries.
* [Can a single mesh warn about an angular null?](MOTION.md) — Directional sensitivity to geometry changes, including false alarms.
* [How often did the verification warning identify a bad look?](PRIME_AUDIT.md) — How often the two-grid check catches aircraft errors point by point.
* [Aircraft holdouts](PRIME.md) — UT Austin metal, resin and open-duct aircraft holdouts.
* [Did the finned-body check identify the misses?](CHECKED.md) — Per-look verification on the finned body against both control meshes.
* [Current solver on the 100 inch finned body](CURRENT.md) — Delivered edge ordering, comparison solver and multiple finned-body controls.
* [Third external comparison on the finned body](SHARP.md) — Third external pin with changed convex crease settings.
* [Updated external comparison on the finned body](REVISED.md) — Updated comparison solver with independent edge settings on both controls.
* [Isolated comparison on the finned body](MATCHED.md) — Fresh processes, same host and common finer-mesh controls.
* [Change due to extrapolation alone](EXTRAPOLATION.md) — Per-sample effect of the extrapolation applied to a direct field.
* [Phase changes that pass a magnitude check](COHERENCE.md) — Local phasor changes even when RCS agrees.
* [Letting the external solver choose shorter or longer edges](EQUAL.md) — Baseline mesh sensitivity and the fastest runs at common error targets.
* [Common finned-body comparison](ROCKET.md) — Earlier timings and the three common rocket controls.
* [Geometry changes between input and solution mesh](GEOMETRY.md) — Distances in both directions and misplaced seams on remeshed surfaces.
* [How much does local geometry control change the field?](LOCAL.md) — Local geometry refinement versus full original sheet solves.
* [Metal contacts in a shuffled STL](ORDERING.md) — Shuffled and labeled contacts, sealed cavities and equal exteriors.
* [Rotated metal shell and solid box](EXTERIOR.md) — Joined PEC shell and solid envelope against the independent dense solver.
* [PEC where only part of a contact matches](NONMATCHING.md) — Anonymous solids with partial contact over a patch or through a volume.
* [Does partial contact recovery preserve the computed field?](CONTACT_FIELDS.md) — Ordering sensitivity in complete partial-contact field calculations.
* [Geometry challenge](CHALLENGE.md) — Awkward input meshes, independent exteriors, orientation and refusals.
* [Independent meridian controls](MERIDIANS.md) — GHOST checks on a duct, thin disk, coatings and material junctions.
* [Narrow gaps with four polarizations](GAPS.md) — Independent vector multipole translations between two spheres.
* [Narrow rectangular groove in a metal cylinder](GROOVE.md) — Quarter-wave resonance and reference sensitivity in a narrow annular slot.
* [Automatic PEC groove refinement](SLOTS.md) — Automatic groove meshing on the pilot and three reserved profiles.
* [Finding wide facing patches across narrow air gaps](SLOT_SURVEY.md) — Opposed air patch detection in grooves, assemblies and thin solids.
* [General triangular mesh near thin rims](RIMS.md) — Rim sizing against meridian and rectangular plate controls.
* [Independent thin-wall comparisons with the external solver](COMPETE.md) — Independent PEC and impedance controls at matching accuracy targets.
* [Exchange of the electric and magnetic fields on impedance walls](EXCHANGE.md) — Impedance wall duality tests and physical errors near low scattering.
* [Finned body with uniform impedance on both solvers](LOADED.md) — Two-current surface comparison with the external impedance solver.

## Largest models and sensitivity to the mesh

* [10 GHz PEC sweep](LARGE_PEC.md) — Resource use, consistency and cancellation inside the metal.
* [10 GHz impedance sweep](LARGE_SKIN.md) — Impedance boundary, resource use and comparison with the time goal.
* [Physical coating beyond the full surface mesh limit](LAYER_CAPACITY.md) — Survey of the physical coating past the full mesh limit.
* [Desktop plans and complete sweeps](DESKTOP.md) — Measured work and resource limits for the largest current sweeps.
* [A changing memory budget at 10 GHz](BUDGET.md) — Consistent preflight limits under changing memory pressure.
* [Compression sensitivity of the two-current surface](RANKS.md) — Effects of block width and local rank thresholds on impedance fields.
* [Loaded skin and explicit layer on the finned body](COATING.md) — Keep the local surface model separate from the resolved dielectric.
* [Sharp layer at the fin root](MITER.md) — Corner offsets, physical displacement and resource limits.
* [Material corners below the long miter limit](EDGE_LAYER.md) — Physical checks and preflight replay of the material edge warning.
* [Resolving the coating near a buried ridge](WEDGE.md) — Sampling at the projected metal rim inside a layered point.
* [Closing a physical layer over a ridge](CAPS.md) — Prisms over a conducting ridge with a regularized tangential field.
* [The material at a sharp edge](BEVEL.md) — Flat ridge caps and pointed miters with separate independent meridians.
* [Sensitivity of a resolved 2 mm coating on fins](MESH_LAYER.md) — Coating sensitivity to resolved corners and independent mesh size changes.
* [Rechecking every look on a finer finned-body mesh](EDGES.md) — Mesh and equation choices, including cases with misleading agreement.
* [Does the field vanish behind the nose?](TIPS.md) — Fixed interior probes on graded tips and different combined-field shares.
* [Isolated points before a symmetry cut](POINTS.md) — Automatic, triangular and tip-graded solutions on pointed and recessed profiles.
* [Local sizing on the assembly rocket](FINS.md) — Training results for the inward thickness test and crease refinement.

## Materials and independent reference calculations

* [Variable anisotropic media with known exterior fields](TENSORS.md) — Interior coordinate transformations with known external scattering.
* [Spatially varying magnetic and dielectric spheres with clipped cell geometry](FLUX_FIELDS.md) — Repeat transformed dielectric and magnetic tensor tests with clipped cell geometry.
* [Translating a narrow band through a fixed grid](MOVED.md) — Shifting the same narrow band relative to two volume grids.
* [A high-contrast sphere after linear convergence](HIGH_CONTRAST.md) — The volume grid against both sphere theory and surface transmission.
* [Low-frequency surface currents](LONG_WAVE.md) — Charge cancellation and conditioning at small electrical sizes.
* [First-order bistatic polarization nulls](BORN_NULLS.md) — Geometry-independent bistatic polarization zeros and measured misses at weak contrast.
* [Transmission through electrically small regions](DUAL_FIELDS.md) — Transmission accuracy and size with two native assemblies before rotation projection.
* [Rotation tests on low-frequency material regions](DUAL_ORBITS.md) — Projecting material responses on verified input rotations at small electrical size.
* [Weak polarization on a volume grid](INTERFACE.md) — Six local material normal rules near a weak polarization zero.
* [Direction of a cut through an edge](TIES.md) — Illumination counts and physical error when several triangles tie for nearest.
* [Tilted ellipsoids in the static limit](ELLIPSOIDS.md) — Triaxial checks against independent electrostatic and magnetostatic limits.
* [Normal choice at finite electrical size](CUT_WAVELENGTH.md) — Interface normals in four finite-frequency spatial material problems.
* [Energy of a uniformly polarized body](STATIC_CHARGE.md) — Surface estimates of static depolarization on prisms, foils and curved solids.
* [Correcting the average field of a single small region](MEAN_FIELDS.md) — A constant-field correction to the volume integral operator against independent static limits.
* [Automatic weak bistatic scattering](WEAK_DISPATCH.md) — Automatic bistatic grid selection on a sphere, tilted ellipsoids and unseen prisms.
* [Weak returns from tilted rectangular prisms](WEAK_BOXES.md) — Search for errors below the first-order response of rotated weak dielectric and magnetic prisms.
* [Resolving the shortest dimension of a volume](CELL_DEPTH.md) — Mean thickness selection and the local grid-change test on triaxial bodies.
* [Accuracy of the reference near a polarization zero](RADIAL_PRECISION.md) — Extended-precision radial and Cartesian angular checks at polarization zeros.
* [Charge and curl cancellation at low frequency](COUPLED_LIMIT.md) — Separating charge and curl leakage on an electrically small material sphere.
* [Low-frequency pilot with free sheet resistance](SHEET_LIMIT.md) — Comparing loaded cycle bases on sheets and a three-way conductor edge.
* [Dissipative free sheets at low frequency](SHEET_CHARGES.md) — Power and angular nulls on dissipative spherical sheets.
* [Retaining an input symmetry in weak returns](AXIS_CYCLE.md) — Which exact isometries to average before scoring weak returns.
* [Automatic low-frequency solution with an axis symmetry check](CYCLE_FIELDS.md) — Automatic recheck of weak dipole minima and current heating.
* [Repeated work in direct volume frequency sweeps](VOLUME_SERIES.md) — Direct volume sweeps with repeated grids, phase shifts and current prediction.
* [Reusing a checked volume response](IMAGES.md) — Independent tests of FFT residuals assembled from solved responses.
* [Inspect the last polarization product](PIVOT_PRODUCTS.md) — Pivot tolerances and the last product in a volume iteration.
* [Bounded batches of volume incident waves](RAYS.md) — Reuse across direct and interpolated volume batches with an independent field check.
* [Independent volume illuminations on an angular cut](MOMENTS.md) — Predict compact volume currents from independent incident directions.
* [New frequency, repeated monostatic direction](VOLUME_CUTS.md) — Repeated monostatic directions across frequencies with sphere and ellipsoid controls.
* [Volume polarization iteration](KRYLOV.md) — Volume iteration, memory use and short recurrences.
* [Volume time forecast](VOLUME_TIME.md) — Forecasting iteration counts before allocating the volume grid.
* [Stress tests of volume recurrences](RECURRENCE.md) — High contrast and near cancellation in volume iteration.
* [Volume resolution in internal wavelengths](ELECTRICAL.md) — Setting volume resolution by the wavelength in the material.
* [Choosing an internal wavelength for a spatial material file](GRID_WAVES.md) — Wavelength estimates from tabulated spatial materials.
* [Volume pulse integration and energy balance](PULSE.md) — Double cube integration and the gap between energy balance and field accuracy.
* [Volume look symmetries and checked sampling](VOLUME_ORBITS.md) — Reflections and axis permutations verified cell by cell for both material tensors.
* [One octant of the volume spectrum](OCTANT.md) — Storing one octant of the Green tensor.
* [When different bulk materials overlap](ORDERED_SOLIDS.md) — Overwritten and intersecting solids in a declared order.
* [Profiling and pruning the volume FFT](FFT.md) — Pruned Cartesian transforms and fused dyads on electric and magnetic polarizations.
* [Fractions of Cartesian cells occupied by each material](CELL_FLUX.md) — Exact signed cell volumes for sloping faces, holes and shared interfaces.
* [A spatial profile between all sampled cell centers](SUBCELL.md) — When two volume grids miss the same thin material band.
* [Passive materials with a nonpositive real coefficient](NEGATIVE.md) — Lossy sign-changing scalar solids, layers and interface waves.
* [Nearly transparent bodies](CONTRAST.md) — Nearly transparent bodies against sphere fields and the weak cuboid limit.
* [Directional and graded surface laws](DIRECTIONAL.md) — Surface tensors, local axes and circular or faceted geometry.
* [Anisotropic coatings with an exact exterior field](TENSOR_SHELL.md) — Spatially varying ε and μ on fitted metal-backed prisms against exact series.
* [Condensing tetrahedral edges by subdomain](FRONTS.md) — Interior elimination on a tree of tetrahedral subdomains.
* [Keeping the transverse edges in the system](SPARSE_PRISMS.md) — Symmetric sparse prism loads on matched shells, including a finned body.
* [Public prism option on physical spherical layers](PRISM_API.md) — Public prism and ordinary surface options against exact layered spheres.
* [Extra electric field variation through a slanted layer](GRADIENT.md) — Normal and curl-free additions and quadratic bases in slanted periodic layers.
* [Through-thickness enrichment on a sharp point](GRADIENT_BODY.md) — Dense bicone solutions with enriched layer fields and an air-only check.
* [Effect of tilted prism edges on the reflection of a flat layer](SHEAR.md) — A slanted physical element can distort phase at fixed normal thickness.
* [Phase and magnitude in a physical backed layer](PLANE.md) — Periodic prism pairs, oblique transfer, depth and angular resolution.
* [Physical coatings with a prism interior](PRISMS.md) — Physical coating shells with a conforming prism interior and a radiating exterior.
* [Tetrahedral fields with an exterior boundary integral](FEM.md) — Tetrahedral edge elements with surface radiation and a Cartesian volume comparison.
* [Rotations on noncircular bodies](LOBES.md) — Repeated noncircular sectors, axis welding and sharing reflected harmonics.
* [Independent Fourier check of round surfaces](RINGS.md) — Meridian Galerkin method with a different basis from the 3-D code.
* [A sheet meeting an impedance cylinder](FLANGE.md) — Junction between an opaque wall and a conducting or resistive sheet.
* [Current sheet inside one dielectric](EMBEDDED.md) — Radial transfer for a sheet in a homogeneous host.
* [Impedance boundary behind a material shell](WALL.md) — Radial and junction checks for a wall behind a material shell.
* [Two lossy materials meeting on a disk](PARTITION.md) — Sensitivity of the transmission and volume methods at a shared interface.
* [Variable media near conductors](HYBRID.md) — Coupling a conductor to the volume equation, including rejected schemes.
* [Sheet and impedance currents coupled to volume polarization](CELLS.md) — Graded host with films, walls and sheets, including large failures.

## Model decisions and numerical checks

* [Enrich the current on fixed faces](ENRICHMENT.md) — Larger current spaces on fixed faces and warnings against independent fields.
* [Normal motion on smooth asymmetric boundaries](STAR_MOTION.md) — Warning and correction tests using smooth input geometry at three current densities.
* [Rotation, scale and the curvature of a loaded surface](STAR_STRESS.md) — Rotation and scale derivatives checked directly on continuous fields.
* [Maxwell controls on smooth three-dimensional surfaces](STAR_REFERENCE.md) — Analytic triaxial and asymmetric targets fitted by Maxwell fields.
* [First variations for facing material spheres](RADIUS.md) — Changing a gap using separate derivatives of the electric and magnetic traces.
* [A translation check from the two exterior currents](TRACTION.md) — Independent exterior Maxwell stress and penetrable boundary identities.
* [Using translation as a check on monostatic fields](TRANSLATION.md) — Testing a translation identity on each PEC co-polar response.
* [First variation of the field with a moving PEC boundary](NORMAL_MOTION.md) — Surface shape derivatives with full currents and signed remeshing distances.
* [Preselection measurements](INVESTIGATION.md) — Initial equation, basis, quadrature and linear algebra choices.
* [Interior continuation and a hard impedance](PROBES.md) — False resonances, hard skins and limits of interior point tests.
* [Interior constraints on the finned body](CHIEF.md) — Interior least squares with separate validation points.
* [Energy budget for all incident polarizations](POWER.md) — Spherical integration, energy conservation and passivity.
* [Multipole iteration on complete current systems](FMM.md) — Full matrix-vector products, iteration, storage and far-field errors.
* [Two nonmatching halves of a circular sheet](DG.md) — Independent mesh halves, central flux, seam penalty and conforming overlay.
* [Complementary low-rank transfer chains](BUTTERFLY.md) — Transfer costs, ranks and physical matrix tests.
* [Interpolation on arbitrary surfaces](ANGLES.md) — Held-out illumination checks and comparison with direct fields.
* [From a job file to GRIM](EXAMPLE.md) — Command line sweep through GRIM with same-mesh and finer controls.
* [Resuming verification after a stop](RESTART.md) — Interrupted and partially cached sweeps through the CLI and GRIM reader.
* [Dense sweeps with reused operators and factors](OPERATOR.md) — Interpolated dense operators and reuse of nearby LU factors.
* [Many frequencies and directions in one call](SPECTRUM.md) — Complex angular and frequency sweeps with and without a common mesh.
* [Material sweeps over complete grids](MATERIAL_SWEEPS.md) — Direct and interpolated fields for lossy media and table breakpoints.
* [Complete Windows and Linux field grids](RELEASE.md) — Processor-dependent meshes and complete archive checks on Windows and Linux.
* [Material spectra near poles](POLES.md) — Surface and bulk losses and band selection near sphere resonances.
* [How far two survey meshes missed a weak return](BAND_DETAIL.md) — Two large outliers checked against denser meshes and the external solver.
* [Dense and axial factor crossover](CROSSOVER.md) — Isolated dense and axial timings on the same current bases.
* [Surface time estimate calibration](FORECAST.md) — Preflight estimates compared with measured runtimes.
* [How long a metal sweep takes after meshing](ESTIMATES.md) — Time estimates for elongated in-memory conductor sweeps.
* [Cancellation inside range compression](CANCEL.md) — Measured stop latency during a range approximation.

## Assembly kernels and processor paths

* [Loading finely tessellated CAD surfaces](INPUT.md) — Time, storage, stop checks and exact block recovery for CAD inputs.
* [Separating the dynamic curl from ordinary assembly](STATIC_CURL.md) — Keeping the ordinary surface instructions unchanged when adding the second kernel.
* [x64 instruction set checks](PORTABLE.md) — Baseline CPU execution in emulation and comparison with vector paths.
* [Source-panel SIMD](WIDE.md) — Vectorization across source triangles.
* [Parallel evaluation of damped waves](DAMPED.md) — Absorbing media and evanescent factors.
* [Fine quadrature on x64](SIX.md) — Higher-order integration at different SIMD widths.
* [Two-current integration profile](MATERIAL_KERNEL.md) — Avoiding repeated operations for coupled currents.
* [Combining the CPU changes in a complete sweep](COMBINED.md) — Complete sweeps combining CPU optimizations on the same meshes.
* [Selecting the scatter path and radial denominator](SCATTER.md) — Current specialization, signed destinations and reciprocal square roots.
* [Sparse row windows for large systems](WINDOWS_MAPS.md) — Fixed and variable sparse row windows across native workers.
* [Locating active triangle halves before integration](SELECTION.md) — Restricting current maps and finding active triangles before integration.
* [Assigning integration work to CPU cores](WORKERS.md) — Splitting physical triangle work across rows, columns or disjoint panels.
* [Writing all symmetry sectors from one physical panel](ORBITS.md) — Shared worker dispatch and direct writes to all symmetry sectors.
* [Reusing a test on the other current](TWINS.md) — Reusing nonlocal electric current tests with signed magnetic source maps.
* [Projecting physical rows into symmetry sectors](PROJECTIONS.md) — Symmetry projection, sparse maps and gathers.
* [Hierarchical BLAS measurements](SHARED.md) — Dispatch through the SciPy BLAS worker pool.
* [Worker pools in the rotational solve](POOL.md) — Cyclic residual and interior products plus mesh floor sensitivity.
* [Redundant CAD rings and spurious cross-polar fields](STRAIGHT.md) — Recovering straight meridians in oversampled CAD and checking GHOST errors.

## Compression, joins and storage

* [Reducing the cost of long interactions over a complete sweep](COORDINATES.md) — Full sweeps with shortened far columns and different native work partitions.
* [Dividing the physical rectangle](PANELS.md) — Worker assignments and compressing exact and interpolated columns together.
* [Can parity sectors share a compression?](PARITY.md) — Reusing paired sectors and transforming the repeated two-current block.
* [Partly separated source intervals](SPLIT.md) — Separate the far part of an interval before integration.
* [Compression after symmetry projection](FOLD.md) — Share a spatial basis across sectors.
* [Projected strips in a complete sweep](COMPACT.md) — Recompress a projected basis after symmetry reduction.
* [Stability of successive range projections](STRIP_STABILITY.md) — Stability of successive projections and direct tests of shortened right factors.
* [Can the row basis use only real arithmetic?](REAL_RANGE.md) — Real arithmetic and removal of the phase before range compression.
* [Cost of compressing individual strips](STRIPS.md) — Compression profiles and basis choices on individual physical rectangles.
* [Recompressing the off-diagonal strips](STACKS.md) — Physical matrix stacks, alternative range finders and row selection.
* [Recompressing spatially ordered columns](BANDS.md) — Approximate the distant columns first and handle the near end separately.
* [Spatial bands through a join and substitution](CHAIN.md) — Effects of column bands on the parent rank and factor.
* [Replaying a full physical symmetry sector](TREES.md) — Frozen physical sectors, full residuals and recompression timing.
* [Matrix products with long reductions](PRODUCT_SHAPES.md) — Repeat long inner products with double-precision witness checks.
* [Multiplication in a physical surface factor](PRODUCT_TILES.md) — Complex matrix products inside a physical sector factorization.
* [Eliminate interior combinations before joining siblings](NESTED.md) — Symmetric elimination on interpolated exterior currents and full-operator corrections.
* [Low-rank incident fields within a direct factor](RESPONSE.md) — Reduce distant inverse images while constructing a symmetric join.
* [A stationary reaction with inexact currents](STATIONARY.md) — Loose inverse, reaction correction and full-row iterative refinement.
* [Combining projected wave panels before substitution](SECTORS.md) — Projecting and solving multiple panels together with disk factors.
* [What fits before merging the strips](FOOTPRINT.md) — Temporary storage with the same ranks before and after strip merging.
* [Do nearby illuminations share a smaller correction space?](RESIDUAL_BASIS.md) — Shared correction directions with a final all-row check on every illumination.
* [Does the smaller inverse help when the time measurements alternate?](REPEATED.md) — Paired inverse trials with each possible order.
* [Selecting the subspace for a cheaper inverse](THINNER.md) — Residual-corrected factors using smaller spectral subspaces in the inverse.
* [Reading shortened inverse blocks](PREFIX.md) — Reading only the parts of the compressed blocks used by inverse factors.
* [Disk transfers during defect correction](WARM.md) — Memory, scratch reads and substitution time with decoded residual blocks.
* [A coarse inverse with current correction](DEFECT.md) — Coarse inverse on complete sweeps, full corrections and resource tradeoffs.
* [Testing compressed child solves on complete sweeps](INVERSE.md) — Bounded low-rank child solves against direct sweeps and a full-row check.
* [Strip boundaries and diagonal thresholds on complete problems](CUTS.md) — Diagonal thresholds and nonuniform partitions through all sectors.
* [When to merge the row strips](EARLY.md) — Disk savings and extra work from merging before factorization.
* [Throughput of the 24-bit scratch format](CODEC.md) — AVX2 scratch conversion, byte identity and old-CPU emulation.
* [Precision of temporary matrix storage](PACKING.md) — Reduced-precision scratch files and lifted field differences.
* [Packed block LDL transpose](LEAVES.md) — Local symmetric factors with a stability check and LU fallback.
* [Bounds on live factor storage](FACTORS.md) — Moving arrays between scratch and RAM in a factor tree.

## Raw records

JSON lines files contain one measurement per line. CSV files store angular data, fields or exceptions. A count over 3 dB below the floor is separate from the count through the floor. Check the treatment of mathematical zeros in the corresponding report.

Run `python -m checks.catalog --check` to verify the index, local links, CSV row widths and JSON syntax without rerunning any solver.
