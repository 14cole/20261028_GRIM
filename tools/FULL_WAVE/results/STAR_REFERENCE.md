# Maxwell controls on smooth three-dimensional surfaces

Fit the two tangential electric and magnetic traces on the actual analytic
boundary. The unknowns are expansion coefficients. This reference uses
no CAD triangles, edge currents, operator assembly or solves from FULL_WAVE.
Check residuals on a second grid, and fields across expansion orders.

## Targets

Let d be a unit vector and u its coordinates in the rotated local axes.
The local radius is the reference length times

~~~text
1 / sqrt(Σ (uᵢ / aᵢ)²) + Σ c u₁^p u₂^q u₃^s.
~~~

Each entry in the polynomial column is (c, (p, q, s)).
[The fixed cases](../checks/star_cases.py) specify translations, rotations,
views and lengths. Angles use the radar convention. Channels are VV, HH, VH, HV.

| Target | GHz | Relative axes | Polynomial | Boundary or filling |
|---|---:|---|---|---|
| axes | 1.27 | (1.084, 0.936, 0.98) | – | PEC |
| twist | 2.86 | (1.055, 0.948, 1.02) | ((0.16, (1, 1, 1)), (-0.043, (2, 1, 0))) | PEC |
| resin | 1.33 | (1.055, 0.948, 1.02) | ((0.16, (1, 1, 1)), (-0.043, (2, 1, 0))) | ε = (3.5-0.02j), μ = (1.14-0.09j) |
| magnet | 2.04 | (0.98, 1.043, 1.011) | ((-0.047, (3, 0, 0)), (0.091, (1, 1, 1)), (0.054, (0, 1, 2))) | ε = (1.66-0.085j), μ = (2.17-0.12j) |
| film | 1.52 | (1.084, 0.936, 0.98) | – | (121+32j) Ω |
| inductive | 1.97 | (0.98, 1.043, 1.011) | ((-0.047, (3, 0, 0)), (0.091, (1, 1, 1)), (0.054, (0, 1, 2))) | (12+208j) Ω |
| capacitive | 1.24 | (1.055, 0.948, 1.02) | ((0.16, (1, 1, 1)), (-0.043, (2, 1, 0))) | (14-112j) Ω |
| contrast | 2.36 | (0.98, 1.043, 1.011) | ((-0.047, (3, 0, 0)), (0.091, (1, 1, 1)), (0.054, (0, 1, 2))) | ε = (6.4-0.054j), μ = (1.068-0.003j) |

## Independent expansion

Use real spatial coordinates, complex scalar harmonics Y of degree ℓ
and order m, b = ∇ΩY / √[ℓ(ℓ+1)] and t = r̂ × b.
For radius ρ in local wavenumber units set

~~~text
M = fℓ(ρ) t
D = [(ρ fℓ)′ / ρ] b + √[ℓ(ℓ+1)] fℓ Y r̂ / ρ.
~~~

D is minus the normalized curl of M. With exp(+jωt), choose f = h⁽²⁾
outside and f = jℓ inside. The two paired fields (E,η₀H) are
(M,−j n D/μ) and (D,−j n M/μ), with n the complex refractive index.
Match both tangential components of both total fields on transmission
interfaces. For metal require Eₜ − Z n̂ × H = 0 with outward normal n̂.
At each direction, phase both incident and received waves about the
given center. The far limits of r exp(jkr) times M and D are
j^(ℓ+1) t / k and j^ℓ b / k in air.

Integrate by Gauss quadrature in cos θ and uniform azimuth using the
analytic radial Jacobian. For degree L use L+3 polar nodes and twice
as many azimuths. Scale rows by the square root of area and normalize
columns. Solve for all incident polarizations by pivoted QR. Test the
unweighted tangential equations on a rotated grid with one extra polar
node. The series need not converge for a larger deformation or a nonsmooth
object. Treat both diagnostics and order changes as evidence, never a bound.

## Measured convergence

AMD EPYC 9V74 80-Core Processor, Linux x64, one thread at low priority on a shared four-core quota.
Wall and CPU seconds cover both orders, held-out traces, far fields and
field export. Peak is process RSS. Rows, columns and residuals are for
the higher order. Max trace is the largest component in incident field
units. RMS is the ratio of Frobenius norms of the residual and excitation.
Main and weak give worst dB changes through −40 dB and below, down to
1e−12 of the peak field across all channels in each higher-order result.
Complex is the maximum field change divided by that peak.

| Case | Order | Rows × unknowns | Wall s | CPU s | MiB | Max trace | RMS | Main dB | Weak dB | Complex |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| axes | 12→16 | 1,444 × 576 | 3.605 | 3.083 | 221.7 | 6.9768e-05 | 1.5303e-05 | 6.7624e-06 | 1.7637e-05 | 7.101e-08 |
| twist | 12→16 | 1,444 × 576 | 3.900 | 3.077 | 221.4 | 0.00045209 | 7.5164e-05 | 0.001263 | 0.0049464 | 8.5543e-06 |
| resin | 12→16 | 2,888 × 1,152 | 8.129 | 6.330 | 280.1 | 2.6301e-05 | 3.5514e-06 | 8.9562e-06 | 8.2395e-06 | 8.1116e-08 |
| magnet | 12→16 | 2,888 × 1,152 | 8.102 | 6.811 | 280.0 | 1.1712e-05 | 2.1855e-06 | 1.1073e-05 | 0 | 2.5823e-07 |
| film | 12→16 | 1,444 × 576 | 2.591 | 2.105 | 221.3 | 0.00010905 | 1.9551e-05 | 3.9572e-05 | 0.00025446 | 7.3387e-07 |
| inductive | 12→16 | 1,444 × 576 | 2.077 | 1.627 | 221.8 | 5.9802e-05 | 1.174e-05 | 9.3958e-05 | 0.0001549 | 6.0932e-07 |
| capacitive | 12→16 | 1,444 × 576 | 2.864 | 2.251 | 221.8 | 6.0106e-05 | 1.3611e-05 | 0.00017709 | 0.0011314 | 2.0936e-06 |
| contrast | 12→16 | 2,888 × 1,152 | 7.385 | 5.985 | 280.1 | 6.3933e-05 | 1.2169e-05 | 0.00017025 | 0.00066154 | 8.0267e-06 |
| axes | 16→20 | 2,116 × 880 | 5.589 | 4.496 | 402.2 | 5.7532e-06 | 1.1127e-06 | 3.6943e-08 | 8.9163e-08 | 3.6304e-10 |
| twist | 16→20 | 2,116 × 880 | 5.636 | 4.492 | 402.2 | 3.4177e-05 | 5.1713e-06 | 3.7092e-06 | 6.1702e-05 | 5.218e-08 |
| resin | 16→20 | 4,232 × 1,760 | 29.146 | 22.765 | 496.0 | 1.6438e-06 | 2.0539e-07 | 2.3692e-08 | 3.3225e-08 | 3.5011e-10 |
| magnet | 16→20 | 4,232 × 1,760 | 33.874 | 24.534 | 496.1 | 5.8877e-07 | 8.7501e-08 | 1.033e-08 | 0 | 1.9847e-10 |
| film | 16→20 | 2,116 × 880 | 8.789 | 6.917 | 402.1 | 8.9972e-06 | 1.4321e-06 | 2.2006e-07 | 1.3395e-06 | 3.9642e-09 |
| inductive | 16→20 | 2,116 × 880 | 8.064 | 6.838 | 402.2 | 3.6125e-06 | 4.9134e-07 | 6.7191e-08 | 3.9752e-07 | 4.4474e-10 |
| capacitive | 16→20 | 2,116 × 880 | 7.889 | 6.222 | 402.3 | 4.9765e-06 | 8.7179e-07 | 6.5724e-07 | 1.1749e-05 | 6.0035e-09 |
| contrast | 16→20 | 4,232 × 1,760 | 31.764 | 24.947 | 498.0 | 4.3052e-06 | 5.5785e-07 | 1.4985e-07 | 1.0014e-06 | 8.6848e-09 |

## Reproduce

See [lower](star_series16.jsonl), [higher](star_series20.jsonl) and
[actual complex controls](star_reference.npz). To rescore without new
solves, use `python -m checks.star_reference`. Run the following
from tools/FULL_WAVE to generate the controls from scratch.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_star_series
for degree in 16 20; do
  (
    for name in axes twist resin magnet film inductive capacitive contrast; do
      nice -n 19 python -m checks.star_cases "$name" --degree "$degree" || exit
    done
  ) >"results/star_series${degree}.jsonl" || exit
done
python -m checks.star_reference --collect
~~~
