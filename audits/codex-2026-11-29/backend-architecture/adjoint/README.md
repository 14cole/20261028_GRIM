# Discrete adjoints for rectangular bistatic jobs

For a job with 180 independent illuminations and two receiver directions, the physical discrete system produces amplitudes L A⁻¹ B, with loads B and exterior observation rows L. Solving AᴴY=Lᴴ and evaluating YᴴB needs only two triangular solves per polarization. This algebraic rearrangement supports lossy material and asymmetric geometry. A predefined 180–360-angle monostatic job needs as many distinct receiver rows as incident columns and offers no such reduction.

The experiment used actual GHOST Dense physical matrices and RHS builders on the same asymmetric, homogeneous dielectric at 2 GHz, specified P1. Relative permittivity was 3.1−0.4i and relative permeability was 1.6−0.2i. Both polarizations were solved. A direct production bistatic computation supplied the 720 complex reference amplitudes. Seven independent random vectors checked construction of the two observation rows against the native projector. On one Linux CPU with single-threaded BLAS, three alternating measurements on a common SciPy LU gave the following medians.

| Unknowns per polarization | Physical forward solve and project, TE / TM | Adjoint solve and project, TE / TM | Maximum complex error / native channel peak |
| ---: | ---: | ---: | ---: |
| 288 | 5.65 / 5.83 ms | 0.377 / 0.402 ms | 1.79e−14 |
| 1,152 | 51.2 / 62.3 ms | 3.10 / 3.34 ms | 5.97e−15 |

These are post-factorization stage timings. Both approaches still need system assembly, factorization and incident-load construction. At 1,152 unknowns, the common LU took 117 and 131 ms, all incident loads took 19 and 24 ms, and the receiver rows took 1.8 and 2.8 ms. The trial did not compare end-to-end wall time or process RAM. It produces receiver-side residuals; it does not recover the surface solution or direct linear-system residual for each incident direction. A production version would need a corresponding output-quality policy, qualification of additional formulations and measurements of complete jobs on actual rectangular workloads. This experiment changed no production source.

Each size directory contains the exact input, all native and trial complex amplitudes, individual timings and error measurements. With a GHOST environment and a checkout of main at `0ebf02758a37f65237cc5fbadea7dda5f31b1892`, run these commands from this directory. Output directories must be new. The recorded measurements also pinned the process to one CPU with `taskset -c 2`.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python adjoint_probe.py "$CHECKOUT" small/fixture.geo rerun-small
python adjoint_probe.py "$CHECKOUT" medium/fixture.geo rerun-medium
```
