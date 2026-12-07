# Airfoil (inches): which method gives the fastest single solve?

Product: main b541b71. Host: Linux, 4 cores, ~15 GiB. 180 angles, TE+TM, one frequency per run,
single timings (solve only). Geometry: `airfoil.geo` as shipped (N = -20, wavelength sizing) plus
copies with N = 1, 2, 4 panels per drawn primitive. Scripts: `one.py`, `bench.sh`, `bench2.sh`,
`table.py`. Raw data: `results/`. No plan was committed before these runs (exploratory timing study).

Accuracy = max |field difference| / peak, vs specified-P3 (2, 5 GHz) or Automatic (10, 18 GHz).

| Method | 2 GHz | 5 GHz | 10 GHz | 18 GHz |
|---|---|---|---|---|
| Coarse mesh N/primitive, P2, density check off | N=1: 2.8 s (1e-4) | N=1: 5.0 s (2e-4) | N=2: 8.2 s (2e-5); N=1 refused | N=4: 22.5 s (1e-5); N=1, N=2 refused |
| Same, P3 | 3.6 s | 5.5 s | 11.7 s | 42.2 s |
| Find converged mesh automatically (Automatic backend) | 7.4 s | 21.8 s | 103 s | 217 s |
| Automatic, forced Dense | 6.6 s | 27.9 s | 203 s | not run |
| Automatic, forced Compressed | 18.4 s | 68.2 s | (= Automatic) | (= Automatic) |
| Specified mesh as shipped, P1 | 18.5 s | 94.5 s | 271 s | not run |
| Specified mesh as shipped, P2 | 53 s | 243 s | not run | not run |
| Specified mesh as shipped, P3 | 105 s | 363 s | not run | not run |

Panels: shipped mesh 3,802 / 9,448 / 18,764 at 2 / 5 / 10 GHz; Automatic 640 / 1,334 / 2,502 / 4,428;
per-primitive 364 (N=1), 714 (N=2), 1,416 (N=4).

Findings
- Fastest: one panel (or a few) per supplied point, P2, `enforce_mesh_density=false`. 3-25 s, agrees
  with the reference to <= 2e-4 of peak (<= 0.02 dB) wherever it ran.
- Too-coarse meshes are refused, not wrong: "Polynomial near quadrature did not converge; refine the
  mesh" (N=1 at 10 GHz; N=1 and N=2 at 18 GHz). With the density check on, explicit small N is
  rejected up front.
- Among stock choices, Automatic is fastest at every frequency: 2.5-4x faster than specified P1.
  Specified P2/P3 on the shipped mesh are the slowest.
- Backend: leave on Automatic. Forced Dense is marginally faster only at 2 GHz; slower from 5 GHz up.

Limits: one geometry, single timings, reference is the finest solve available at each frequency,
N=3 not tried, the density check is a safety guard that the fastest route switches off.
