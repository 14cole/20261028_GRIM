# Regular near-pair integration

[Research report](README.md) · [Reproduce](REPRODUCE.md) · [C arithmetic](panels.c) · [Python binding](panels.py)

## Which calculation changes?

The coefficient builder integrates the two-dimensional Green function and its directional derivative against the basis functions on two straight panels. The stock implementation for regular, separated near pairs first materializes tensor grids of differences, distances, special-function values and weights. The proposed kernel streams one point into four complex basis moments for each requested layer. It reuses the source coordinates along a row. It needs two output blocks per pair and fixed local scratch per call, plus the gathered geometry arrays. Its compute work remains proportional to the number of pairs times 16 squared.

The kernel can serve many boundary conditions because its inputs are the geometry, medium, basis and operator requirements. Dielectric transmission, conductor, sheet and coating coefficients are combined by the existing formulation after integration. The solver selects all regular pairs. There is no routing by shape name, panel count in a fixture, frequency index or reference answer.

## Formula

Let $r$ be distance, $k$ the wavenumber, $z=kr$ and $x=|z|^2/4$. Put $p=1/(2\pi)$, $H_0=0$ and $H_m=\sum_{j=1}^m 1/j$ for $m>0$. Define

$$
a_m=\frac{[-(k/|k|)^2]^m}{(m!)^2},\qquad
L=p(\gamma+i\arg k)+i/4,\qquad
F_m=a_m(L-pH_m),\qquad B_m=p a_m/2.
$$

For the outgoing convention used in GHOST, $G=i H_0^{(2)}(kr)/4$. Substitution of the Bessel series for $J_0$ and $Y_0$ gives

$$
G=\sum_{m\ge0}x^m (F_m+B_m\log x).
$$

Applying $r\partial_r=2x\partial_x$ gives

$$
r\partial_rG=\sum_{m\ge0}x^m\left(2mF_m+p a_m+2m B_m\log x\right).
$$

Project the second expression by $(\mathbf r\cdot\hat n)/r^2$ for the observation normal and reverse the sign for the source normal, where the displacement runs from source to observation. Four real-argument Horner chains with complex coefficients provide these expressions at the same Gauss nodes as stock. The logarithm is evaluated once. Standard P1 factors $(1-t,t)$ and panel-length scaling complete the Galerkin block. Retaining orders 0 through 12 and using $x\le1$ makes the first omitted scalar coefficient at most $1/(13!)^2$ in magnitude. The tail after that decreases at least geometrically by $1/14^2$ before the harmonic and derivative factors. This controls analytic series truncation only. It gives no universal relative bound on a vanishing derivative, a cancelled matrix entry or a scattered field.

## Guard and exclusions

* Use the existing fixed separated-pair classification and prepared P1 geometry. Quadrature order must be 16 and the batch must contain between 1 and 65,536 pairs. Check dtype and shape, obtain aligned contiguous arrays and keep their owning references alive across the native call.
* Restrict $\Re k>0$, $\Im k\le0$, $10^{-30}\le |k|\le10^{30}$, $r^2>10^{-24}$ and $2.5\times10^{-25}<x\le1$. Reject non-finite outputs. If any node fails, the batch returns to the untouched stock calculation. Its partial candidate sums are never scattered. The research driver requires the compiled library at startup. An unavailable routine inside the adapter is also tested.
* Existing self, acute, gap, adaptively subdivided and higher-order treatments remain separate. The joint version additionally uses the [0051 endpoint method](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/METHOD.md) on eligible touching pairs. The two paths address disjoint work. No change to far-list construction, factorization, RHS strategy, thresholds or resource admission.
* This research build targets the pinned Linux ABI. It has no product loader or alternate release binary. A release would need Windows implementation checks, native manifest and ABI review, and resource validation. An unvalidated direct C caller could pass incompatible buffer sizes.

## Evidence design

Use equal-order comparisons against SciPy Hankel functions to test the expansion and derivative conventions. Higher-order Gauss checks probe the accuracy of the retained quadrature on smooth pairs. Separate those from full same-mesh dense solves and independent mesh convergence. Preserve failures, including cases where product-quality evidence differs from an offline all-row test. A time result is useful only within the scope of its accuracy checks. Imperfect meshes, very small far fields and ill-conditioned systems require separate evidence.

For each monostatic column the dense reference explicitly forms the residual with the original full matrix. The physical test uses the original scale. The equilibrated test uses the original dense factor's row and column scaling. The field error for each angle is the complex amplitude discrepancy divided by the maximum reference amplitude of that polarization. For the additional null study the peak is per incident direction and polarization. Phase and magnitude are evaluated at reference amplitudes of at least 1e−4 of peak. Darker samples use peak-relative complex discrepancy. The 1e−5 degree and 1e−5 dB targets are exploratory diagnostics only.
