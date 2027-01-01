# Extra electric field variation through a slanted layer

Keep the exact [slanted stack problem](SHEAR.md), including material order, lateral cell size, oblique angles and power normalization. Compare 50 configurations per method and interval count. Each case tests 432 directions and all four complex reflection coefficients. The cross channels should vanish. All diagonal controls are within 40 dB of unit incident amplitude. A case passes if the maximum absolute discrepancy over the full matrix stays within 0.02 and both diagonal magnitudes stay within 1 dB at every look. The independent normal test alone uses a 0.01 absolute tolerance.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority BLAS thread on a shared four-core quota. Timings include element setup, dense periodic solve, independent transfers and checks. Use CPU seconds for the shortest solves. Peak MiB includes earlier rows of the same command. The periodic matrices are tiny. Wall times here cannot predict a full 3-D speedup.

## Spaces

* **Linear** uses the original edge element. Extra subdivisions add tangential traces and new transverse coefficients.
* **Normal** adds the vertical variation λᵢ(1 − 2w) ∇w per transverse edge. This can cancel the spurious normal component at normal incidence.
* **Gradient** adds ∇[λᵢ w(1 − w)] per transverse edge. Its curl is zero and its tangential component vanishes at both horizontal ends. The nodal side trace matches that on the adjacent element. It enriches the scalar potential space.
* **Quadratic** also adds w(1 − w) times each Whitney tangential field. Its derivatives contribute to the curl. The full space permits quadratic tangential and linear transverse polynomials in reference coordinates.

For each method compare the two-by-two normal-incidence matrix against a separate transfer derivation. The first two additions remove the linear vertical defect. For the parabola b = w(1 − w), the projection of b onto the linears is its mean 1/6 and the remaining variance is 1/180. The dimensionless bubble stiffness is K/3 − M(1/30 + s²/180) for K = 1/(μkd), M = εkd and shear s. The end-to-bubble entry is −M/12 at each end. Eliminate the bubble and propagate the resulting two-port admittance. The orthogonal polarization uses s = 0. The largest absolute difference from the independent discrete formulas was 8.0688e-13.

## Equal error thresholds

n is the count of intervals in each physical layer. N is the unknown count in a single-material cell. The matched stack has two layers. The time columns sum all 50 configurations. Worst and Cross give absolute complex errors. Normal and All count passes of the respective criteria.

| Method | n | N | Normal | All | Worst | Cross | Worst dB | Wall s | CPU s | Peak MiB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| linear | 1 | 3 | 18 | 19 | 1.9999 | 0.9879 | 25.903 | 0.4833 | 0.4708 | 126.1 |
| linear | 2 | 7 | 26 | 26 | 1.8078 | 0.90402 | 22.044 | 0.7411 | 0.7296 | 126.1 |
| linear | 4 | 15 | 34 | 27 | 1.7204 | 0.70885 | 8.7368 | 1.9510 | 1.9164 | 126.1 |
| linear | 8 | 31 | 42 | 30 | 0.77417 | 0.23908 | 3.0918 | 9.2866 | 9.1029 | 126.1 |
| gradient | 1 | 4 | 50 | 18 | 1.6078 | 0.19723 | 3.2838 | 0.9761 | 0.6415 | 133.3 |
| gradient | 2 | 9 | 50 | 28 | 1.5591 | 0.15476 | 2.5333 | 2.3588 | 1.0374 | 133.3 |
| gradient | 4 | 19 | 50 | 30 | 0.94123 | 0.13421 | 2.5541 | 8.9073 | 3.6667 | 133.3 |
| normal | 1 | 4 | 50 | 16 | 1.4692 | 0.028646 | 2.348 | 3.3567 | 0.6868 | 133.3 |
| normal | 2 | 9 | 50 | 25 | 1.0277 | 0.057307 | 1.5111 | 1.5740 | 1.2093 | 133.3 |
| normal | 4 | 19 | 50 | 30 | 0.51005 | 0.097989 | 2.0999 | 5.1446 | 3.7923 | 133.3 |
| quadratic | 1 | 7 | 48 | 28 | 1.7049 | 0.7009 | 25.417 | 3.2164 | 0.9685 | 133.3 |
| quadratic | 2 | 15 | 50 | 30 | 0.78904 | 0.21517 | 2.8279 | 2.7304 | 2.1133 | 133.3 |
| quadratic | 4 | 31 | 50 | 30 | 0.45233 | 0.13071 | 2.5927 | 12.9163 | 9.1643 | 133.3 |

## Same number of unknowns

Compare a quadratic cell with twice the number of ordinary intervals. All unknowns, including the two incident ports, are counted once. A tie in pass/fail does not mean identical complex fields.

| Quadratic n | Linear n | Both pass | Only quadratic | Only linear | Neither |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 26 | 2 | 0 | 22 |
| 2 | 4 | 27 | 3 | 0 | 20 |
| 4 | 8 | 30 | 0 | 0 | 20 |

## Interpretation

All gradient cells pass the normal test. At oblique incidence the same cells can still show errors near unity, including unwanted polarization coupling. Additional vertical functions alone cannot control the oblique response. Compare [all cells](gradient_cells.csv), [original runs](sheared.jsonl) and [added runs](gradient_prism.jsonl). The experiment uses the same two exterior orders as the original study and excludes a physical edge.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.sheared >results/sheared.jsonl
nice -n 19 python -m checks.gradient_prism >results/gradient_prism.jsonl
python -m checks.gradient_report
python -m unittest checks.test_gradient checks.test_plane_prism
~~~
