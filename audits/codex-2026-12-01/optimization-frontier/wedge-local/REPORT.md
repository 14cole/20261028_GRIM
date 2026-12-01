# Repeated wedge exponents on a fixed-reference frequency sweep

## Change

The optional public `mesh_reference_ghz` argument requests one mesh sized against the supplied sweep. In the shipping 2-D code at main `3087561cce9d973041e9145ed979a31b2dcb0fe1`, sharp-corner grading computes singular exponents from the ordered sector angles and the reciprocal magnitudes of the permittivity or permeability. Whenever a material is constant across the sweep, a corner receives the same arguments at every frequency.

The unapplied `local-wedge.patch` changes only `_sharp_vertices` in `tools/GHOST/ghost_backend/twod/geometry.py`. It marks an exact (polarization, ordered sector angle/coefficient pairs) tuple after its first encounter in each individual corner arc. Later encounters still sample the material, including validation, and retain the already-considered minimum. The first evaluation uses the original bisection and the original order. The signature is discarded at the end of that arc and distinguishes TE from TM even where they have equal coefficients. Single-frequency work allocates no set. There is no lookup shared between corners, meshes, solver calls, threads, or machines. The change does not retain panels or fields. A fully dispersive arc can temporarily hold two signatures per distinct frequency. Positive finite computed coefficients are compared exactly as Python floats.

## Controls

`check.py` runs the unmodified baseline and patched source in separate interpreters. It parses every actual wedge call, its first occurrence within each arc, the returned exponent and the complete sharp-vertex mapping using binary64 hex strings. The revised call sequence and results match exactly the baseline with only repeats removed. Both trees perform the same material lookups and produce the same notices. The cases span an asymmetric dielectric triangle and an open V with two wall arcs at its hinge.

| Input | Main calls | Revised calls |
|---|---:|---:|
| Constant lossy dielectric, six tones | 36 | 6 |
| Shipping frequency table with repeats, independent TE and TM changes, and a one-ULP step | 36 | 15 |
| Shipping frequency table with all coefficients distinct | 36 | 36 |
| Two requests outside the table's characterized range, exercising the existing local exception path | 24 | 15 |
| Single tone | 6 | 6 |
| Open V, including coincident mathematical inputs at distinct wall arcs | 48 | 8 |
| Empty frequency list at the low-level helper | 6 | 6 |

## Complete solve

An asymmetric 37 mm lossy dielectric pentagon (relative epsilon 2.1−0.12i, mu 1.04−0.02i), 13 equally spaced frequencies from 2 to 15 GHz, 15 GHz common reference, 180 monostatic angles and both polarizations. This exercises the public fixed-mesh API with shipping Dense, linear basis, global grading, and Linux native libraries. The GUI ordinarily sizes each frequency separately. Both trees build the mesh at each of the 13 frequencies. The candidate changes only the repeated corner calculation. Each variant ran in three fresh, alternating processes pinned to one Linux core. Wall time runs from the start of the Python script before NumPy/GHOST imports to the returned result, including measurement hooks. Peak RSS is the Linux process high-water mark.

| Result | Main | Local change |
|---|---:|---:|
| Complete wall time, s (three fresh processes) | 9.005, 8.841, 8.669 | 6.850, 6.500, 6.674 |
| Median wall time, s | 8.841 | 6.674 |
| Median peak RSS, MiB | 108.23 | 108.29 |
| Wedge-exponent computations per job | 1,690 | 130 |

The median job took **24.5% less time** on this fixture. All 4,680 complex returned amplitudes (and every recorded per-angle residual) were bit-identical. The sub-0.1 MiB median RSS difference is below the observed spread. Every range and the raw measurements are in `results/summary.json`. This measurement supports independent review of the local change. It cannot establish a 24.5% improvement for routine GUI sweeps or dispersive materials.

The comparisons check the coordinate bytes of every 170-panel mesh, every complex field and per-angle residual byte, solver information and warnings, and the discrete-system gate. The fixed-mesh run performs no mesh-convergence certificate. The fixture, raw fields and residuals, exact-call traces, memory and timings are included. The material tables in the focused controls are production `MediumTable` objects.

## Reproduce

From this study directory with a git checkout pointing to the baseline, create a separate export and apply the research patch only there. Choose an available core in `TEST_CPU`. The shipped Linux libraries are in the archive.

```bash
export REPO=/path/to/20261028_GRIM
export MAIN=$(mktemp -d)
export CAND=$(mktemp -d)
git -C "$REPO" archive 3087561 tools/GHOST/ghost_backend | tar xf - -C "$MAIN"
git -C "$REPO" archive 3087561 tools/GHOST/ghost_backend | tar xf - -C "$CAND"
research_patch="$PWD/local-wedge.patch"
(cd "$CAND" && git -c core.whitespace=cr-at-eol apply "$research_patch")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TEST_CPU=1
python check.py "$MAIN" "$CAND" results
bash jobs.sh
python score.py
```

The repository's usual GUI workflow, other geometries, Windows, parallel sweeps, and a physical 32 GB workstation were outside these full-job timings.
