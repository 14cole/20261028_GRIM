# Shipping GHOST comparison on literal coated polygons

At 2.5 GHz the current Automatic workflow selected Dense for every test. The certified curves of all three routes closely matched the higher-resolution literal-polygon results. Forced Compressed used a single full-size operator tile on the published meshes. At these small sizes it took longer and used slightly more process memory than forced Dense. A separate experiment below applies stricter, matched acceptance rules to both shipping matrix solvers.

## Release Automatic mesh workflow

All three geometries have a PEC core and one homogeneous lossy coating. The common fixtures specify relative permittivity 2.6−0.12i, relative permeability 1.15−0.04i and lengths in metres. Each test used both co-polarizations. Standard Automatic mesh selection was active with panel overrides cleared on both curves. The user-selected backend was either Automatic, Dense or Compressed. Automatic preferred Dense at 384/393 unknowns; small reference meshes stayed at P1 under all three routes. The tables use the actual public solver, normal run-recovery files and the standard GRIM export. Each timing starts with reading the input .geo and ends when the requested .grim is on disk. They include input parsing, physical mesh selection, both refinement solves, quality checks and writing the output. Python/GUI startup and offline audit extraction are outside the interval.

One Linux process was pinned to CPU 4 with one BLAS/assembly thread per run. Two fresh processes ran per route and grid, Dense and Compressed in reversed order on the second pass. Automatic controls were run separately. RSS is the largest Linux process high-water mark measured by the end of export across the two runs. Timings with only two observations and shared machine activity support short-case comparisons, not portable performance predictions. Individual repeats are in summary.json.

| Geometry / incident directions | Mesh base → published panels | Largest system | Automatic s / MiB | Dense s / MiB | Compressed s / MiB | Largest complex field error against refined reference |
|---|---:|---:|---:|---:|---:|---:|
| regular32 / 180 | 160 → 240 | 384 | 1.665 / 103.9 | 1.610 / 103.8 | 2.237 / 106.9 | 0.01345% |
| asymmetric / 180 | 174 → 250 | 393 | 1.967 / 104.6 | 1.647 / 104.0 | 2.012 / 107.4 | 0.03284% |
| asymmetric / 360 | 174 → 250 | 393 | 1.775 / 105.1 | 1.625 / 105.0 | 2.178 / 107.6 | 0.03301% |
| near_gap / 180 | 174 → 250 | 393 | 1.818 / 104.3 | 1.615 / 104.1 | 2.213 / 107.6 | 0.03056% |

Errors use the largest magnitude of a complex angular difference divided by the peak magnitude in the same reference polarization. Every requested angle was checked. The 180-angle references used finely subdivided P1 on the same polygons (regular32 at 16, asymmetric and near_gap at 128 subdivisions per input edge). The asymmetric 360-angle reference used P2 at 64 subdivisions; the 32→64 P2 change was at most 0.000972% of the channel peak, and even-direction agreement with the fine P1 reference was within 0.000193%. These reference resolutions do not prove zero continuum error.

Two fresh output grids from a fixed route agreed within 0 of the channel peak. Forced Dense and Compressed on the accepted shipping meshes differed by at most 1.27e-13 of peak. All release mesh and discrete gates passed. Standard policy permits up to a 5% peak-normalized base/fine change along with limits on RMS, phase and dB. Its measured peak changes on these examples were 0.0200–0.0327%. A numerical tolerance on changes across two meshes is distinct from a comparison with the refined benchmark.

In six additional untimed wrapper traces, native table interpolation, far-block assembly and scatter ran on every geometry and backend. Native near-box routines ran on the near-gap fixture. All recorded native wrapper calls succeeded. This does not imply every stage was native code. The small Compressed matrices retained one full operator tile, zero low-rank operator tiles, and used the approximate hierarchical inverse with ACA construction. Published factor metadata reported zero dense fallbacks and zero GMRES columns. All six diagnostic .grim outputs are archived, and their times are excluded.

## Matched adaptive acceptance using the shipping matrix solvers

Both backends used a separate research driver around the unmodified public specified-mesh solver, strict discrete quality gates, public condition estimation, standard RHS compression in Auto, one thread, both channels and 180 directions. It starts with four subdivisions per literal input edge and a P2 basis, then doubles the subdivisions up to 64. Each comparison uses the maximum complex-field change over every requested angle divided by the current field peak of that polarization. The driver requires two consecutive changes no greater than half the stated target in both polarizations, then exports that accepted level to a .grim. This reproduces a common acceptance rule through a separate spatial method; it is an experimental driver around shipping Dense and Compressed. Its initial grid, degrees of freedom and candidate levels differ from the alternative solver’s.

Both target checkpoints share one forward refinement sequence per process. The cost shown at each target is cumulative from reading and parsing the original geometry through the first accepted public .grim export. The tighter measurement conservatively includes the preceding looser-target export. Audit NPZ/JSON writing is subtracted. Both runs retain only the previous angular fields between successive levels. Reference fields are read in a separate script after timing and are never used for mesh or route selection.

| Geometry / target | Subdivisions accepted / unknowns per polarization | Dense cumulative s / peak MiB | Compressed cumulative s / peak MiB | Largest delivered error vs independent P1 reference |
|---|---:|---:|---:|---:|
| asymmetric / 0.1% | 16 / 942 | 3.71 / 139.5 (2 runs) | 5.83 / 139.9 (2 runs) | 0.00387% |
| asymmetric / 0.01% | 64 / 3648 | 26.75 / 780.4 (2 runs) | 39.16 / 356.8 (2 runs) | 0.00019% |
| near_gap / 0.1% | 16 / 942 | 3.97 / 141.5 (2 runs) | 5.50 / 139.8 (2 runs) | 0.00369% |
| near_gap / 0.01% | 64 / 3648 | 28.01 / 775.2 (2 runs) | 41.26 / 350.5 (2 runs) | 0.00016% |

At 268 unknowns, the Compressed inverse builder used some local dense fallbacks. At 942 unknowns, four full operator tiles were retained. At 1,848 and 3,648 unknowns the shipping operator selected the H-matrix representation. For 3,648 the fraction of coefficients requested was 45.9% for the asymmetric fixture and 44.6% for the gap fixture. The retained operator was 69–75 MiB per polarization, and maximum block ranks were 27–33. The final-level inverse reported zero dense fallbacks and zero GMRES columns. This larger run tests actual hierarchical compression.

A trusted specified mesh changes the cost comparison. On the two fixtures, individual Dense P2 levels at 4 subdivisions (268 unknowns) achieved 0.0479–0.0559% measured error, and at 16 subdivisions (942 unknowns) 0.00369–0.00387%. The first-run level costs were roughly 0.83–1.01 s and 2.25–2.38 s respectively. Those individual timings and errors were measured inside the ladder; an operator would need independent grounds to choose the mesh in advance. They cannot be credited as blind adaptive decisions.

Large refinements increase Dense memory much faster than the stock run. Qualifying the alternative method against this matched rule and independently checking the actual reference error are both necessary for an efficiency comparison. For the ordinary GRIM target, the stock results already achieved below 0.1% in these cases. Choosing the stricter matched rule answers a different cost question. The mesh convergence tests remain empirical.

## Reproduction and evidence

Run with the GHOST dependencies for main 0ebf02758a37f65237cc5fbadea7dda5f31b1892, the sibling fixtures/reference/adaptive folders and an available CPU. The file pairs.sh skips completed timed records. Start with fresh output folders for a full rerun. The research matched.sh script skips completed ladders and requires a fresh folder for a new ladder.

```sh
CPU=4 ./pairs.sh /path/to/checkout
CPU=4 ./automatic.sh /path/to/checkout
CPU=4 ./matched.sh /path/to/checkout
python verify.py
python summarize.py
python report.py
```

The results directory contains complete output files, public nine-column numeric tables per polarization, raw complex fields and run metadata. In the initial copies, two optional table columns were left blank by an extraction error. recover_columns.py restores the phase from the original bare amplitude with GHOST’s own scalar phase expression and the per-angle linear residual from that original .grim. Later runs copied all nine production columns directly. This affects the auxiliary audit copies only. A logging assumption about optional Compressed operator metadata also interrupted an early matched ladder after three completed levels. That incomplete run is retained separately in measurements_incomplete and excluded from all results.
