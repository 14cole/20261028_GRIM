"""Build the review index and check linked evidence. Uses only the standard library."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import re


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'results'
INDEX = DATA/'README.md'
GROUPS = [
    ('External controls and the comparison solver', {
        'VEHICLES':'Four review drawings, missing-fin grids and physical dielectric layer at an absolute floor',
        'WINDOWS_REPEAT':'Repeat four-core Windows assembly benchmark in reverse order',
        'WINDOWS':'Same-runner Windows wall time, process peak and retained cross-platform fields',
        'DELIVERY':'Final public solver and all three external defaults at matched accuracy',
        'INTERMEDIATE':'Single-grid edge and grading changes on bare and loaded fins at 1.5 GHz',
        'ACCEPTANCE':'Rescore the main comparisons offline from retained complex amplitudes',
        'BLIND':'Held-out shape and material tests with independent controls',
        'ANNULUS':'An off-axis magnetic ring by auxiliary dipoles and a modal Müller equation',
        'FAMILY_ANGLE':'All four channels at original fixture angles with independently refined meridians',
        'ROUND_CHANGE':'Apply the selected second-order field formula to resonant slots',
        'RING_CUT':'Recompute weak returns with the public two-grid circular option',
        'FAMILY_CHANGE':'Coherent extrapolation and missed warnings in the noncoplanar returns',
        'FAMILY':'Sphere series, round-body controls and the external dense solver',
        'BEMPP':'Independent 3-D quadrature on folded sheets and nonmagnetic or magnetic bricks',
        'FOLD_GRID':'Two graded mesh sequences at a folded sheet bistatic minimum',
        'AUSTIN':'Published computations and measured RCS, separated by source',
        'CHORD_FIELDS':'Complex scattering on tangent and crease fits of the same aircraft',
        'CHORD':'Curvature between straight input vertices compared to analytic surfaces and aircraft',
        'AIRFRAME':'Geometry sensitivity with fixed aircraft connectivity and finer source surfaces',
        'CALIBRATION':'Choosing a local warning rule on round bodies',
        'WARNINGS':'Testing the preselected warning on other geometries',
        'MOTION':'Directional sensitivity to geometry changes, including false alarms',
        'PRIME_AUDIT':'How often the two-grid check catches aircraft errors point by point',
        'PRIME':'UT Austin metal, resin and open-duct aircraft holdouts',
        'CHECKED':'Per-look verification on the finned body against both control meshes',
        'CURRENT':'Delivered edge ordering, comparison solver and multiple finned-body controls',
        'SHARP':'Third external pin with changed convex crease settings',
        'REVISED':'Updated comparison solver with independent edge settings on both controls',
        'MATCHED':'Fresh processes, same host and common finer-mesh controls',
        'EXTRAPOLATION':'Per-sample effect of the extrapolation applied to a direct field',
        'COHERENCE':'Local phasor changes even when RCS agrees',
        'EQUAL':'Baseline mesh sensitivity and the fastest runs at common error targets',
        'ROCKET':'Earlier timings and the three common rocket controls',
        'GEOMETRY':'Distances in both directions and misplaced seams on remeshed surfaces',
        'LOCAL':'Local geometry refinement versus full original sheet solves',
        'ORDERING':'Shuffled and labeled contacts, sealed cavities and equal exteriors',
        'EXTERIOR':'Joined PEC shell and solid envelope against the independent dense solver',
        'NONMATCHING':'Anonymous solids with partial contact over a patch or through a volume',
        'CONTACT_FIELDS':'Ordering sensitivity in complete partial-contact field calculations',
        'CHALLENGE':'Awkward input meshes, independent exteriors, orientation and refusals',
        'MERIDIANS':'GHOST checks on a duct, thin disk, coatings and material junctions',
        'GAPS':'Independent vector multipole translations between two spheres',
        'GROOVE':'Quarter-wave resonance and reference sensitivity in a narrow annular slot',
        'SLOTS':'Automatic groove meshing on the pilot and three reserved profiles',
        'SLOT_SURVEY':'Opposed air patch detection in grooves, assemblies and thin solids',
        'RIMS':'Rim sizing against meridian and rectangular plate controls',
        'COMPETE':'Independent PEC and impedance controls at matching accuracy targets',
        'EXCHANGE':'Impedance wall duality tests and physical errors near low scattering',
        'LOADED':'Two-current surface comparison with the external impedance solver',
    }),
    ('Largest models and sensitivity to the mesh', {
        'LARGE_PEC':'Resource use, consistency and cancellation inside the metal',
        'LARGE_SKIN':'Impedance boundary, resource use and comparison with the time goal',
        'LAYER_CAPACITY':'Survey of the physical coating past the full mesh limit',
        'DESKTOP':'Measured work and resource limits for the largest current sweeps',
        'BUDGET':'Consistent preflight limits under changing memory pressure',
        'RANKS':'Effects of block width and local rank thresholds on impedance fields',
        'COATING':'Keep the local surface model separate from the resolved dielectric',
        'MITER':'Corner offsets, physical displacement and resource limits',
        'EDGE_LAYER':'Physical checks and preflight replay of the material edge warning',
        'WEDGE':'Sampling at the projected metal rim inside a layered point',
        'CAPS':'Prisms over a conducting ridge with a regularized tangential field',
        'BEVEL':'Flat ridge caps and pointed miters with separate independent meridians',
        'MESH_LAYER':'Coating sensitivity to resolved corners and independent mesh size changes',
        'EDGES':'Mesh and equation choices, including cases with misleading agreement',
        'TIPS':'Fixed interior probes on graded tips and different combined-field shares',
        'POINTS':'Automatic, triangular and tip-graded solutions on pointed and recessed profiles',
        'FINS':'Training results for the inward thickness test and crease refinement',
    }),
    ('Materials and independent reference calculations', {
        'TENSORS':'Interior coordinate transformations with known external scattering',
        'FLUX_FIELDS':'Repeat transformed dielectric and magnetic tensor tests with clipped cell geometry',
        'MOVED':'Shifting the same narrow band relative to two volume grids',
        'HIGH_CONTRAST':'The volume grid against both sphere theory and surface transmission',
        'LONG_WAVE':'Charge cancellation and conditioning at small electrical sizes',
        'BORN_NULLS':'Geometry-independent bistatic polarization zeros and measured misses at weak contrast',
        'DUAL_FIELDS':'Transmission accuracy and size with two native assemblies before rotation projection',
        'DUAL_ORBITS':'Projecting material responses on verified input rotations at small electrical size',
        'INTERFACE':'Six local material normal rules near a weak polarization zero',
        'TIES':'Illumination counts and physical error when several triangles tie for nearest',
        'ELLIPSOIDS':'Triaxial checks against independent electrostatic and magnetostatic limits',
        'CUT_WAVELENGTH':'Interface normals in four finite-frequency spatial material problems',
        'STATIC_CHARGE':'Surface estimates of static depolarization on prisms, foils and curved solids',
        'MEAN_FIELDS':'A constant-field correction to the volume integral operator against independent static limits',
        'WEAK_DISPATCH':'Automatic bistatic grid selection on a sphere, tilted ellipsoids and unseen prisms',
        'WEAK_BOXES':'Search for errors below the first-order response of rotated weak dielectric and magnetic prisms',
        'CELL_DEPTH':'Mean thickness selection and the local grid-change test on triaxial bodies',
        'RADIAL_PRECISION':'Extended-precision radial and Cartesian angular checks at polarization zeros',
        'COUPLED_LIMIT':'Separating charge and curl leakage on an electrically small material sphere',
        'SHEET_LIMIT':'Comparing loaded cycle bases on sheets and a three-way conductor edge',
        'SHEET_CHARGES':'Power and angular nulls on dissipative spherical sheets',
        'AXIS_CYCLE':'Which exact isometries to average before scoring weak returns',
        'CYCLE_FIELDS':'Automatic recheck of weak dipole minima and current heating',
        'VOLUME_SERIES':'Direct volume sweeps with repeated grids, phase shifts and current prediction',
        'IMAGES':'Independent tests of FFT residuals assembled from solved responses',
        'PIVOT_PRODUCTS':'Pivot tolerances and the last product in a volume iteration',
        'RAYS':'Reuse across direct and interpolated volume batches with an independent field check',
        'MOMENTS':'Predict compact volume currents from independent incident directions',
        'VOLUME_CUTS':'Repeated monostatic directions across frequencies with sphere and ellipsoid controls',
        'KRYLOV':'Volume iteration, memory use and short recurrences',
        'VOLUME_TIME':'Forecasting iteration counts before allocating the volume grid',
        'RECURRENCE':'High contrast and near cancellation in volume iteration',
        'ELECTRICAL':'Setting volume resolution by the wavelength in the material',
        'GRID_WAVES':'Wavelength estimates from tabulated spatial materials',
        'PULSE':'Double cube integration and the gap between energy balance and field accuracy',
        'VOLUME_ORBITS':'Reflections and axis permutations verified cell by cell for both material tensors',
        'OCTANT':'Storing one octant of the Green tensor',
        'ORDERED_SOLIDS':'Overwritten and intersecting solids in a declared order',
        'FFT':'Pruned Cartesian transforms and fused dyads on electric and magnetic polarizations',
        'CELL_FLUX':'Exact signed cell volumes for sloping faces, holes and shared interfaces',
        'SUBCELL':'When two volume grids miss the same thin material band',
        'NEGATIVE':'Lossy sign-changing scalar solids, layers and interface waves',
        'CONTRAST':'Nearly transparent bodies against sphere fields and the weak cuboid limit',
        'DIRECTIONAL':'Surface tensors, local axes and circular or faceted geometry',
        'TENSOR_SHELL':'Spatially varying ε and μ on fitted metal-backed prisms against exact series',
        'FRONTS':'Interior elimination on a tree of tetrahedral subdomains',
        'SPARSE_PRISMS':'Symmetric sparse prism loads on matched shells, including a finned body',
        'PRISM_API':'Public prism and ordinary surface options against exact layered spheres',
        'GRADIENT':'Normal and curl-free additions and quadratic bases in slanted periodic layers',
        'GRADIENT_BODY':'Dense bicone solutions with enriched layer fields and an air-only check',
        'SHEAR':'A slanted physical element can distort phase at fixed normal thickness',
        'PLANE':'Periodic prism pairs, oblique transfer, depth and angular resolution',
        'PRISMS':'Physical coating shells with a conforming prism interior and a radiating exterior',
        'FEM':'Tetrahedral edge elements with surface radiation and a Cartesian volume comparison',
        'LOBES':'Repeated noncircular sectors, axis welding and sharing reflected harmonics',
        'RINGS':'Meridian Galerkin method with a different basis from the 3-D code',
        'FLANGE':'Junction between an opaque wall and a conducting or resistive sheet',
        'EMBEDDED':'Radial transfer for a sheet in a homogeneous host',
        'WALL':'Radial and junction checks for a wall behind a material shell',
        'PARTITION':'Sensitivity of the transmission and volume methods at a shared interface',
        'HYBRID':'Coupling a conductor to the volume equation, including rejected schemes',
        'CELLS':'Graded host with films, walls and sheets, including large failures',
    }),
    ('Model decisions and numerical checks', {
        'ENRICHMENT':'Larger current spaces on fixed faces and warnings against independent fields',
        'STAR_MOTION':'Warning and correction tests using smooth input geometry at three current densities',
        'STAR_STRESS':'Rotation and scale derivatives checked directly on continuous fields',
        'STAR_REFERENCE':'Analytic triaxial and asymmetric targets fitted by Maxwell fields',
        'RADIUS':'Changing a gap using separate derivatives of the electric and magnetic traces',
        'TRACTION':'Independent exterior Maxwell stress and penetrable boundary identities',
        'TRANSLATION':'Testing a translation identity on each PEC co-polar response',
        'NORMAL_MOTION':'Surface shape derivatives with full currents and signed remeshing distances',
        'INVESTIGATION':'Initial equation, basis, quadrature and linear algebra choices',
        'PROBES':'False resonances, hard skins and limits of interior point tests',
        'CHIEF':'Interior least squares with separate validation points',
        'POWER':'Spherical integration, energy conservation and passivity',
        'FMM':'Full matrix-vector products, iteration, storage and far-field errors',
        'DG':'Independent mesh halves, central flux, seam penalty and conforming overlay',
        'BUTTERFLY':'Transfer costs, ranks and physical matrix tests',
        'ANGLES':'Held-out illumination checks and comparison with direct fields',
        'EXAMPLE':'Command line sweep through GRIM with same-mesh and finer controls',
        'RESTART':'Interrupted and partially cached sweeps through the CLI and GRIM reader',
        'OPERATOR':'Interpolated dense operators and reuse of nearby LU factors',
        'SPECTRUM':'Complex angular and frequency sweeps with and without a common mesh',
        'MATERIAL_SWEEPS':'Direct and interpolated fields for lossy media and table breakpoints',
        'RELEASE':'Processor-dependent meshes and complete archive checks on Windows and Linux',
        'POLES':'Surface and bulk losses and band selection near sphere resonances',
        'BAND_DETAIL':'Two large outliers checked against denser meshes and the external solver',
        'CROSSOVER':'Isolated dense and axial timings on the same current bases',
        'FORECAST':'Preflight estimates compared with measured runtimes',
        'ESTIMATES':'Time estimates for elongated in-memory conductor sweeps',
        'CANCEL':'Measured stop latency during a range approximation',
    }),
    ('Assembly kernels and processor paths', {
        'INPUT':'Time, storage, stop checks and exact block recovery for CAD inputs',
        'STATIC_CURL':'Keeping the ordinary surface instructions unchanged when adding the second kernel',
        'PORTABLE':'Baseline CPU execution in emulation and comparison with vector paths',
        'WIDE':'Vectorization across source triangles',
        'DAMPED':'Absorbing media and evanescent factors',
        'SIX':'Higher-order integration at different SIMD widths',
        'MATERIAL_KERNEL':'Avoiding repeated operations for coupled currents',
        'COMBINED':'Complete sweeps combining CPU optimizations on the same meshes',
        'SCATTER':'Current specialization, signed destinations and reciprocal square roots',
        'WINDOWS_MAPS':'Fixed and variable sparse row windows across native workers',
        'SELECTION':'Restricting current maps and finding active triangles before integration',
        'WORKERS':'Splitting physical triangle work across rows, columns or disjoint panels',
        'ORBITS':'Shared worker dispatch and direct writes to all symmetry sectors',
        'TWINS':'Reusing nonlocal electric current tests with signed magnetic source maps',
        'PROJECTIONS':'Symmetry projection, sparse maps and gathers',
        'BLAS':'Whole-sweep costs with independent BLAS thread limits',
        'SHARED':'Dispatch through the SciPy BLAS worker pool',
        'POOL':'Cyclic residual and interior products plus mesh floor sensitivity',
        'STRAIGHT':'Recovering straight meridians in oversampled CAD and checking GHOST errors',
    }),
    ('Compression, joins and storage', {
        'COORDINATES':'Full sweeps with shortened far columns and different native work partitions',
        'PANELS':'Worker assignments and compressing exact and interpolated columns together',
        'PARITY':'Reusing paired sectors and transforming the repeated two-current block',
        'SPLIT':'Separate the far part of an interval before integration',
        'FOLD':'Share a spatial basis across sectors',
        'COMPACT':'Recompress a projected basis after symmetry reduction',
        'STRIP_STABILITY':'Stability of successive projections and direct tests of shortened right factors',
        'REAL_RANGE':'Real arithmetic and removal of the phase before range compression',
        'STRIPS':'Compression profiles and basis choices on individual physical rectangles',
        'STACKS':'Physical matrix stacks, alternative range finders and row selection',
        'BANDS':'Approximate the distant columns first and handle the near end separately',
        'CHAIN':'Effects of column bands on the parent rank and factor',
        'TREES':'Frozen physical sectors, full residuals and recompression timing',
        'PAIRED_CPU':'Interleaved physical panel fills with double-precision witness checks',
        'PRODUCT_SWEEPS':'Complete impedance solves with alternative matrix product shapes',
        'PRODUCT_SHAPES':'Repeat long inner products with double-precision witness checks',
        'PRODUCT_TILES':'Complex matrix products inside a physical sector factorization',
        'NESTED':'Symmetric elimination on interpolated exterior currents and full-operator corrections',
        'RESPONSE':'Reduce distant inverse images while constructing a symmetric join',
        'STATIONARY':'Loose inverse, reaction correction and full-row iterative refinement',
        'SECTORS':'Projecting and solving multiple panels together with disk factors',
        'FOOTPRINT':'Temporary storage with the same ranks before and after strip merging',
        'RESIDUAL_BASIS':'Shared correction directions with a final all-row check on every illumination',
        'REPEATED':'Paired inverse trials with each possible order',
        'THINNER':'Residual-corrected factors using smaller spectral subspaces in the inverse',
        'PREFIX':'Reading only the parts of the compressed blocks used by inverse factors',
        'WARM':'Memory, scratch reads and substitution time with decoded residual blocks',
        'DEFECT':'Coarse inverse on complete sweeps, full corrections and resource tradeoffs',
        'INVERSE':'Bounded low-rank child solves against direct sweeps and a full-row check',
        'CUTS':'Diagonal thresholds and nonuniform partitions through all sectors',
        'EARLY':'Disk savings and extra work from merging before factorization',
        'CODEC':'AVX2 scratch conversion, byte identity and old-CPU emulation',
        'PACKING':'Reduced-precision scratch files and lifted field differences',
        'LEAVES':'Local symmetric factors with a stability check and LU fallback',
        'FACTORS':'Moving arrays between scratch and RAM in a factor tree',
    }),
]


def index():
    seen = set()
    lines = ['# Evidence for review','',
             'Start with the [coverage table](../SUPPORT.md) and the '
             '[method and conventions](../METHOD.md). The [work log](../LOG.md) '
             'records decisions in run order. Use the commands in the reports to '
             'regenerate individual results from tools/FULL_WAVE.','',
             'A series or controlled independent calculation can reveal physical error. '
             'An experimental measurement also contains target, material and range '
             'uncertainties. A change between two meshes measures sensitivity. '
             'A field comparison on the same mesh isolates the algorithm, and a '
             'matrix comparison alone has no direct dB interpretation. Earlier '
             'experiments include rejected methods and earlier code revisions.','',
             'Prior to the [release grid investigation](../LOG.md#trace-the-surface-before-changing-production-meshes), '
             'the remesher used NumPy quicksort for equal priorities. For historical '
             'replays use the solver at `8b6d03e` on the original CPU dispatch path. '
             'To repeat a single `checks.measure` call with the old ordering, '
             'run `checks.legacy_measure` with the same arguments. For the '
             'preselection mesh defaults in older reports, use '
             '`fin_refine=false` or the solver at `7a51516`. The rim controls and '
             'isolated comparison name their choices explicitly. Compare the '
             'actual unknown count, factor choice, precision and symmetry group '
             'in each raw record before interpreting a timing difference.','']
    for title,items in GROUPS:
        lines.extend(['## '+title,''])
        for key,note in items.items():
            path = DATA/(key+'.md')
            if not path.is_file():
                continue
            assert path.name not in seen
            seen.add(path.name)
            name = path.read_text(encoding='utf8').splitlines()[0].removeprefix('# ')
            lines.append(f'* [{name}]({path.name}) — {note}.')
        lines.append('')
    missing = set(p.name for p in DATA.glob('*.md'))-seen-{INDEX.name}
    if missing:
        raise ValueError('Unindexed reports '+str(sorted(missing)))
    lines += ['## Raw records','',
              'JSON lines files contain one measurement per line. CSV files store '
              'angular data, fields or exceptions. A count over 3 dB below the floor '
              'is separate from the count through the floor. Check the treatment of '
              'mathematical zeros in the corresponding report.','',
              'Run `python -m checks.catalog --check` to verify the index, local links, '
              'CSV row widths and JSON syntax without rerunning any solver.','']
    return '\n'.join(lines)


def bad_constant(text):
    raise ValueError('Nonfinite JSON number '+text)


def check():
    if not INDEX.exists() or INDEX.read_text(encoding='utf8')!=index():
        raise ValueError('Stale index. Regenerate with python -m checks.catalog')
    for p in sorted([*ROOT.glob('*.md'),*DATA.glob('*.md')]):
        for target in re.findall(r'\]\(([^)\s]+)\)',p.read_text(encoding='utf8')):
            base = target.split('#')[0]
            if not base or '://' in base:
                continue
            if not (p.parent/base).exists():
                raise ValueError(f'Missing local link from {p.name} to {target}')
    for p in sorted(DATA.glob('*.jsonl')):
        with p.open(encoding='utf8') as f:
            count = 0
            for count,row in enumerate(f,1):
                try:
                    record = json.loads(row,parse_constant=bad_constant)
                    if not isinstance(record,dict):
                        raise ValueError('Expected an object')
                except ValueError as exc:
                    raise ValueError(f'{p.name} line {count} — {exc}') from exc
            if not count:
                raise ValueError(f'Empty result set {p.name}')
    for p in sorted(DATA.glob('*.csv')):
        with p.open(encoding='utf-8-sig',newline='') as f:
            rows = csv.reader(f,strict=True)
            width = len(next(rows))
            for i,row in enumerate(rows,2):
                if len(row)!=width:
                    raise ValueError(f'{p.name} row {i} has {len(row)} fields, expected {width}')
    print('Verified report index, local file links, JSON lines and CSV structure.')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--check',action='store_true')
    if p.parse_args().check:
        check()
    else:
        INDEX.write_text(index(),encoding='utf8')
