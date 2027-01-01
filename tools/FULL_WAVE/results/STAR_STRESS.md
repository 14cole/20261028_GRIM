# Rotation, scale and the curvature of a loaded surface

Test [the analytical shape formulas](RADIUS.md) before applying them
to flat triangles. The [Maxwell expansions](STAR_REFERENCE.md) give
the full exterior traces. No triangle current or fitted curvature enters
this test. Use the peak of each derivative over all tested directions
and polarizations as its own amplitude scale.

## Two changes with independent predictions

For rotation about the monostatic look r through the center c, take
w = r × (x − c). The radar direction does not change. The incident
and receiving polarizations in the body frame rotate through the
opposite angle. The derivatives of V and H are −H and V. Hence

~~~text
D = [ 0  1 ; −1  0 ]
F′ = Dᵀ F + F D
   = k² ∫ w·T_air n dS / (4π).
~~~

The full stress gives the torque column. Its symmetry makes its angular
momentum flux conserved. For dilation take w = x − c. Independently
rerun both boundary problems at fractional size changes ±2e−5 and form
a centered difference. Wavenumber, center, constitutive properties and
incident amplitude stay fixed.

For each motion the normal formula uses (w·n) times the jump in normal
stress. On a scalar impedance boundary with normalized impedance z add
j z Jᵦ·(2S − tr(S) I) Jₐ / k to the exterior normal stress, where S is
the surface derivative of the normal. Evaluate S by two centered
differences of the analytic normal and position. The flat columns omit
this term, which vanishes for a sphere, PEC and transmission media.

## Results

AMD EPYC 9V74 80-Core Processor, Linux x64 under shared load, one low-priority thread per process.
Wall and CPU seconds include all three expansion solves, moment
evaluation and saving the fields. MiB is peak RSS. Suffix is degree.
Trace is maximum boundary discrepancy in units of incident field.
Every derivative error is the largest absolute complex difference
divided by the independent derivative peak. This is a test of the
formula on smooth bodies. It gives no error bound near a corner.

| Case | GHz | Wall s | CPU s | MiB | Trace | Torque | Rotation flat | Rotation | Dilation flat | Dilation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| film-9 | 1.52 | 1.472 | 1.198 | 91.1 | 0.007466 | 2.9009e-05 | 0.048064 | 0.00029873 | 0.022511 | 3.0251e-05 |
| axes-16 | 1.27 | 6.739 | 5.625 | 212.3 | 6.68e-05 | 1.0689e-09 | 4.0859e-09 | 4.0859e-09 | 1.8344e-09 | 1.8344e-09 |
| twist-16 | 2.86 | 6.375 | 5.225 | 212.2 | 0.0004181 | 2.9199e-08 | 3.0352e-07 | 3.0352e-07 | 5.993e-08 | 5.993e-08 |
| resin-16 | 1.33 | 19.806 | 14.500 | 317.6 | 2.534e-05 | 7.4977e-11 | 1.5313e-09 | 1.5313e-09 | 1.4071e-08 | 1.4071e-08 |
| magnet-16 | 2.04 | 26.769 | 21.304 | 317.9 | 8.964e-06 | 7.6893e-12 | 2.8606e-10 | 2.8606e-10 | 1.9628e-08 | 1.9628e-08 |
| film-16 | 1.52 | 4.811 | 3.958 | 212.1 | 0.0001063 | 1.198e-09 | 0.04828 | 2.4197e-08 | 0.022507 | 3.6306e-09 |
| inductive-16 | 1.97 | 4.199 | 3.380 | 212.3 | 5.781e-05 | 7.1759e-10 | 0.015638 | 1.6187e-09 | 0.032025 | 1.717e-08 |
| capacitive-16 | 1.24 | 6.910 | 5.716 | 214.7 | 5.848e-05 | 9.7869e-09 | 0.034523 | 9.3818e-08 | 0.052408 | 3.2685e-08 |
| contrast-16 | 2.36 | 18.594 | 14.921 | 318.1 | 6.193e-05 | 2.6208e-09 | 8.5705e-09 | 8.5705e-09 | 3.0379e-06 | 3.0379e-06 |

## Reproduce

[Pilot](star_stress9.jsonl), [full study](star_stress16.jsonl),
[fields and derivatives](star_stress.npz). Run `python -m checks.star_stress_report`
to rescore offline. From tools/FULL_WAVE use

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch
python -m unittest checks.test_star_stress
nice -n 19 python -m checks.star_stress film --degree 9 >results/star_stress9.jsonl
(
  for name in axes twist resin magnet film inductive capacitive contrast; do
    nice -n 19 python -m checks.star_stress "$name" --degree 16 || exit
  done
) >results/star_stress16.jsonl
python -m checks.star_stress_report --collect
~~~
