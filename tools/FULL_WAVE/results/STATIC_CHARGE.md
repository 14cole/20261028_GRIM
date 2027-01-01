# Energy of a uniformly polarized body

Let V be the volume and n the outward normal. The static field averaged over the volume, from a uniform polarization P, equals −N P. Applying the divergence theorem once to the observation coordinate and once to the source gives

```text
N = ∫S ∫S n(x)n(y)ᵀ / (4π |x−y|) dSᵧ dSₓ / V .
```

In general N describes a test with prescribed uniform polarization. The actual field inside a dielectric need not be uniform. Symmetry follows by interchanging x and y, positivity from static energy, and tr N = 1 from the Laplacian of the Newton potential. Test the trace before normalizing. In the candidate correction use the symmetric result divided by its trace.

## Independent controls

For ellipsoids use the [continuous solution](ELLIPSOIDS.md) at the specified axis ratios. The polyhedron in the calculation differs from that smooth boundary. The prism control uses precisely the same solid with either 12 or 192 triangles. Let a, b, c be the widths along the principal directions. Only faces normal to the first axis contribute to the first diagonal entry. Integrating first in the common z direction reduces the product of two triangular overlap functions to

```text
J(r) = c asinh(c/r) − c² / (sqrt(c²+r²)+r)
N₁₁ = 2/(πabc) ∫₀ᵇ (b−y) [J(y) − J(sqrt(y²+a²))] dy .
```

Integrate numerically with y = b t². Permute axes and rotate the diagonal tensor with the body. For the prisms use extrinsic x, y, z rotations by 23°, −47° and 18°.

| prism | a | b | c |
|---|---:|---:|---:|
| cube | 1.0 | 1.0 | 1.0 |
| brick | 1.0 | 0.68 | 0.34 |
| fin | 1.0 | 0.63 | 0.035 |
| foil | 1.0 | 0.9 | 0.003 |

## Static quadrature

For one triangle with side lengths lᵢ and perimeter p, its self mean of 1/R is (4/3) Σ log(p/(p−2lᵢ))/lᵢ. The difference domain consists of six triangular sectors. At radial fraction r the overlap area is A(1−r)². The radial integral is 1/3 and the tangential integrals reduce to the three edge potentials, each counted twice. Near a degenerate triangle evaluate the line logarithm by two inverse hyperbolic sines.

For distinct patches use the following cutoffs on center distance divided by the sum of the radii about each centroid. Start with the first applicable rule. The first two columns use products of symmetric triangle rules. The next two integrate the potential of the larger triangle analytically and test the other one. When the radii agree within 2% of the larger, average both orders. The last rule clusters samples along all three edges.

| level | 3 × 3 above | 6 × 6 above | 12 tests above | closest tests |
|---:|---:|---:|---:|---:|
| 0 | 3 | 1.65 | 0.95 | 48 |
| 1 | 6 | 2 | 1.12 | 108 |
| 2 | 12 | 3 | 1.4 | 243 |
| 3 | 24 | 5 | 2 | 588 |

## Accuracy and work

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker sharing a four-core quota. NumPy 2.3.5, SciPy 1.17.0. Wall and CPU seconds include one complete static dyad calculation, including the first library load at level 0. Peak RSS is cumulative across the four levels in one process per geometry. Report maximum absolute entry errors before and after dividing by the trace and the normalized difference from level 3 on the same triangles. These are operator tests. No incident waves or RCS amplitudes enter this comparison.

| shape | faces | level | trace − 1 | raw error | normalized error | vs 3 | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cube | 12 | 0 | +3.341e-05 | 1.114e-05 | 1.665e-16 | 1.665e-16 | 0.00382 | 0.00381 | 70.9 |
| cube | 12 | 1 | +2.507e-06 | 8.356e-07 | 1.665e-16 | 1.665e-16 | 0.01953 | 0.00945 | 70.9 |
| cube | 12 | 2 | +3.439e-09 | 1.146e-09 | 1.11e-16 | 1.665e-16 | 0.00904 | 0.00899 | 71.0 |
| cube | 12 | 3 | -2.93e-10 | 9.768e-11 | 1.665e-16 | 0 | 0.02512 | 0.02512 | 71.0 |
| cube | 192 | 0 | -6.184e-06 | 2.663e-06 | 6.014e-07 | 6.014e-07 | 0.03708 | 0.02043 | 70.8 |
| cube | 192 | 1 | +8.548e-07 | 2.868e-07 | 3.013e-09 | 3.005e-09 | 0.04056 | 0.04046 | 70.8 |
| cube | 192 | 2 | -5.993e-09 | 2.389e-09 | 3.909e-10 | 3.836e-10 | 0.31095 | 0.23729 | 70.8 |
| cube | 192 | 3 | -2.502e-10 | 9.072e-11 | 7.307e-12 | 0 | 2.04305 | 1.59083 | 70.8 |
| brick | 12 | 0 | +0.0007995 | 0.0002933 | 0.0001697 | 0.0001697 | 0.00584 | 0.00583 | 71.0 |
| brick | 12 | 1 | +5.732e-06 | 2.133e-06 | 5.089e-07 | 5.089e-07 | 0.04680 | 0.00364 | 71.1 |
| brick | 12 | 2 | +4.257e-08 | 1.739e-08 | 8.317e-09 | 8.349e-09 | 0.00817 | 0.00817 | 71.1 |
| brick | 12 | 3 | -3.884e-10 | 1.399e-10 | 4.294e-11 | 0 | 0.13065 | 0.01319 | 71.1 |
| brick | 192 | 0 | -5.655e-05 | 2.365e-05 | 6.677e-06 | 6.678e-06 | 0.03168 | 0.03246 | 70.7 |
| brick | 192 | 1 | +3.572e-08 | 1.789e-07 | 1.75e-07 | 1.75e-07 | 0.10193 | 0.07906 | 70.7 |
| brick | 192 | 2 | -2.654e-09 | 2.422e-09 | 2.596e-09 | 2.618e-09 | 0.29110 | 0.25981 | 70.7 |
| brick | 192 | 3 | -3.153e-10 | 1.153e-10 | 2.638e-11 | 0 | 1.10047 | 0.87545 | 70.7 |
| fin | 12 | 0 | +0.004123 | 0.001622 | 0.0002421 | 0.0002421 | 0.02902 | 0.02480 | 70.9 |
| fin | 12 | 1 | +6.688e-05 | 2.625e-05 | 3.858e-06 | 3.86e-06 | 0.00736 | 0.00426 | 70.9 |
| fin | 12 | 2 | -3.123e-06 | 1.226e-06 | 1.823e-07 | 1.804e-07 | 0.01502 | 0.01431 | 70.9 |
| fin | 12 | 3 | -3.327e-08 | 1.305e-08 | 1.942e-09 | 0 | 0.03598 | 0.01660 | 70.9 |
| fin | 192 | 0 | +0.001133 | 0.0004465 | 6.997e-05 | 6.997e-05 | 0.32528 | 0.13193 | 70.8 |
| fin | 192 | 1 | -1.124e-05 | 4.384e-06 | 5.27e-07 | 5.269e-07 | 1.00513 | 0.22727 | 70.8 |
| fin | 192 | 2 | +7.233e-08 | 2.637e-08 | 2.648e-09 | 2.715e-09 | 0.67523 | 0.54066 | 70.8 |
| fin | 192 | 3 | -1.933e-09 | 7.742e-10 | 1.234e-10 | 0 | 1.56031 | 1.28393 | 70.8 |
| foil | 12 | 0 | +0.05698 | 0.02246 | 0.0003852 | 0.0003852 | 0.01022 | 0.01022 | 70.7 |
| foil | 12 | 1 | +0.000488 | 0.0001923 | 3.472e-06 | 3.466e-06 | 0.00640 | 0.00634 | 70.7 |
| foil | 12 | 2 | +4.755e-06 | 1.874e-06 | 3.306e-08 | 2.713e-08 | 0.02935 | 0.00828 | 70.8 |
| foil | 12 | 3 | +8.261e-07 | 3.256e-07 | 5.93e-09 | 0 | 0.01636 | 0.01624 | 70.8 |
| foil | 192 | 0 | +0.01452 | 0.005723 | 0.0001021 | 0.0001021 | 0.11911 | 0.05072 | 71.0 |
| foil | 192 | 1 | +0.0001447 | 5.701e-05 | 1.021e-06 | 1.021e-06 | 0.21118 | 0.08122 | 71.0 |
| foil | 192 | 2 | +1.629e-06 | 6.427e-07 | 1.456e-08 | 1.456e-08 | 0.72283 | 0.28387 | 71.0 |
| foil | 192 | 3 | -9.468e-09 | 3.716e-09 | 7.126e-12 | 0 | 1.17900 | 0.78056 | 71.0 |
| round | 1280 | 0 | +2.814e-06 | 9.38e-07 | 1.665e-16 | 4.441e-16 | 0.25756 | 0.09104 | 71.5 |
| round | 1280 | 1 | +1.935e-07 | 6.449e-08 | 2.22e-16 | 1.11e-16 | 0.43749 | 0.37750 | 71.5 |
| round | 1280 | 2 | -9.376e-10 | 3.125e-10 | 1.665e-16 | 2.776e-16 | 1.62037 | 1.30584 | 71.5 |
| round | 1280 | 3 | -4.043e-11 | 1.348e-11 | 3.331e-16 | 0 | 9.28646 | 4.17827 | 71.5 |
| slant | 1280 | 0 | +1.734e-07 | 1.947e-06 | 1.962e-06 | 8.179e-08 | 1.79436 | 0.26284 | 71.4 |
| slant | 1280 | 1 | +1.872e-07 | 1.962e-06 | 1.979e-06 | 1.139e-08 | 0.79480 | 0.56932 | 71.4 |
| slant | 1280 | 2 | -8.686e-10 | 1.99e-06 | 1.99e-06 | 1.658e-10 | 1.11695 | 0.94675 | 71.4 |
| slant | 1280 | 3 | -3.949e-11 | 1.99e-06 | 1.99e-06 | 0 | 7.67759 | 5.70926 | 71.4 |
| long | 1280 | 0 | -1.043e-05 | 1.118e-05 | 9.279e-06 | 2.703e-06 | 0.18530 | 0.14634 | 71.6 |
| long | 1280 | 1 | +6.214e-07 | 7.116e-06 | 7.229e-06 | 1.657e-07 | 0.31276 | 0.30550 | 71.6 |
| long | 1280 | 2 | -2.259e-08 | 7.197e-06 | 7.192e-06 | 2.993e-09 | 1.55026 | 1.21659 | 71.6 |
| long | 1280 | 3 | -1.577e-10 | 7.192e-06 | 7.192e-06 | 0 | 10.05669 | 8.29891 | 71.6 |
| blade | 1280 | 0 | -6.417e-06 | 1.293e-05 | 1.137e-05 | 1.195e-06 | 0.15385 | 0.13439 | 71.8 |
| blade | 1280 | 1 | +3.337e-07 | 1.057e-05 | 1.065e-05 | 7.404e-08 | 0.45529 | 0.36391 | 71.8 |
| blade | 1280 | 2 | +7.626e-09 | 1.059e-05 | 1.059e-05 | 7.508e-09 | 2.01647 | 1.52300 | 71.8 |
| blade | 1280 | 3 | -5.044e-10 | 1.06e-05 | 1.06e-05 | 0 | 7.78988 | 6.44087 | 71.8 |
| tilted | 1280 | 0 | -1.883e-07 | 2.886e-06 | 2.877e-06 | 2.056e-07 | 0.31334 | 0.28574 | 71.3 |
| tilted | 1280 | 1 | +1.713e-07 | 2.907e-06 | 2.915e-06 | 8.112e-09 | 0.41236 | 0.33466 | 71.3 |
| tilted | 1280 | 2 | -1.15e-09 | 2.923e-06 | 2.923e-06 | 1.686e-10 | 0.79935 | 0.65636 | 71.3 |
| tilted | 1280 | 3 | -4.059e-11 | 2.923e-06 | 2.923e-06 | 0 | 5.72320 | 4.35415 | 71.3 |
| ferrite | 1280 | 0 | -2.657e-06 | 5.015e-06 | 5.478e-06 | 6.708e-07 | 0.26362 | 0.22434 | 71.7 |
| ferrite | 1280 | 1 | +1.021e-07 | 5.481e-06 | 5.461e-06 | 2.211e-08 | 0.31440 | 0.25544 | 71.7 |
| ferrite | 1280 | 2 | -1.566e-09 | 5.483e-06 | 5.483e-06 | 6.438e-10 | 1.49927 | 1.03357 | 71.7 |
| ferrite | 1280 | 3 | -8.328e-11 | 5.483e-06 | 5.483e-06 | 0 | 4.60671 | 3.66233 | 71.7 |

## Across all shapes

| level | worst trace error | worst vs 3 | worst normalized | total CPU s |
|---:|---:|---:|---:|---:|
| 0 | 0.05698 | 0.0003852 | 0.0003852 | 1.425 |
| 1 | 0.000488 | 3.86e-06 | 1.065e-05 | 2.658 |
| 2 | 4.755e-06 | 1.804e-07 | 1.059e-05 | 8.043 |
| 3 | 8.261e-07 | 0 | 1.06e-05 | 37.246 |

Use level 1 as a candidate. A large trace defect suggests repeating with a finer rule. A small defect can conceal a traceless error. Check the resulting complex fields separately.

## Repeat from the tool directory

Use Zig 0.13.0 for the optional Linux prototype. The rescore needs only the records, Python, NumPy and SciPy.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch
zig cc -target x86_64-linux-gnu.2.28 -march=x86_64 -std=c11 -O3 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror -shared -s -fPIC checks/depolarization.c -o scratch/depolarization.so -lm
for i in {0..13}; do
  nice -n 19 python -m checks.depolarization_probe "$i" || exit
done >results/static_charge.jsonl
python -m checks.static_charge_report
```
