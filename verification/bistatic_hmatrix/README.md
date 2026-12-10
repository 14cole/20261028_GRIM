# Fixed P1 bistatic hierarchical operator

A read-only study on product commit `2bba25b` compared Dense and explicitly requested Compressed on the supplied lossy dielectric square. The experiment permits the fixed global P1 CPU-double Compressed request in a disposable process. The normal public survey entry, matrix assembly, condition probes, residual gate and full off-backscatter projection remain active. Each frequency uses both polarizations. This is an uncertified same-mesh comparison.

The fixture is a 0.1 m square with relative permittivity 4 − 0.2i and relative permeability 1. Each of the four edges has 384 panels, giving 1,536 total panels and 3,072 unknowns per polarization. The frequency is 3 GHz. Six incidence angles and thirteen distinct receiver angles give 78 complex outputs per polarization. The mesh is deliberately fine for its electrical size. The run uses one thread on hosted Ubuntu 24.04.

| Measured quantity | Dense | Compressed |
|---|---:|---:|
| Fresh wall time, both polarizations | 7.65 s | 13.19 s |
| Peak resident memory | 421 MiB | 245 MiB |
| Retained operator per polarization, VV / HH | 144 / 144 MiB | 64.3 / 64.1 MiB |
| Low-rank interaction lists per polarization | — | 22 / 22 |
| Maximum retained far rank, VV / HH | — | 22 / 21 |

Instrumentation saw two Dense factors and two hierarchical factors, one per polarization in each solve. Peak-normalized maximum complex-field differences against Dense were 1.44e-12 VV and 1.24e-12 HH. All four quality gates passed.

This one trial establishes off-backscatter numerical agreement and lower peak RAM on this fixture. It establishes no automatic switching threshold, physical accuracy bound or general speedup. Certification, multiple frequencies, worker reservations, other material combinations, Windows and larger electrical sizes require separate evidence.

The workflow runs `python verification/bistatic_hmatrix/run.py`. It launches Dense and Compressed in separate processes and writes their numeric complex arrays, literal geometry, per-process records, host details and summary. The `bistatic-p1-hmatrix` artifact on run 48437005864 contains the original output, including both sets of complex fields. The retained `summary.json` in this directory was read from that run's log.

https://github.com/14cole/20261028_GRIM/actions/runs/48437005864
