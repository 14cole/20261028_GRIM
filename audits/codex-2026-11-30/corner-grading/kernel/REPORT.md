# Independent check of the repaired P1 quadrature

We used the captured slanted, separated panel endpoints, a deliberately exact dyadic collinear pair, a 40 nm physical normal-offset control, a 2 μm bend of one endpoint, and a translated pair. We recomputed Green and normal-derivative blocks for both choices of differentiated panel. Geometry projections use 68-decimal-digit arithmetic on the exact input binary64 coordinates. Tensor Gauss orders 44 and 72 check the reference integration. SciPy evaluates the Hankel functions; selected values on every run are checked separately with arbitrary-precision mpmath. Absolute errors are Frobenius norms of the complex 2 × 2 blocks.

We exercised the original and patched production kernels, both with the bundled native box calculation and with that calculation forced to its Python alternative. A validation cap of two subdivisions prevents spending unbounded time reproducing the known cancellation. Main completed four of ten pair/differentiation combinations on either route. It exhausted the cap for the captured pair, exact collinearity and translated coordinates. The local-frame patch completed all ten on both routes. Its largest absolute S-block error was 1.96e−21 and its largest K-block error 2.58e−21. The exactly collinear case gave zero. For the captured near-zero K blocks, with norms around 1e−19, relative differences can approach a percent even though the absolute error is around 2e−21. For the two genuinely nonzero offset/bend controls the largest relative K-block discrepancy was below 4.3e−13. Thus, keeping small physical offsets and suppressing coordinate cancellation are both tested.

The translated fixture uses the actually rounded translated input coordinates for its reference. Translation to a distant coordinate origin can itself change the geometry at floating-point precision. The scalar and end-to-end tests are in ../p1/.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check.py "$CHECKOUT" repeated-base
python check.py "$CHECKOUT" repeated-base-python --python
python check.py "$FIXED" repeated-candidate
python check.py "$FIXED" repeated-candidate-python --python
```
