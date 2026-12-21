# What changes in the calculation

## The shared integration rule

In a piecewise linear (P1) Galerkin boundary element calculation, adjacent straight panels share a physical endpoint. Evaluating their singular interaction requires a different quadrature from a distant pair. The same local rule is used in the dense matrix and the near interactions of a hierarchical matrix. The candidate removes one integration dimension here. It uses no symmetry, material lookup heuristic or geometry-specific choice.

Let the two vectors away from the common vertex be $d_o,d_s$, and write $(x,y)=u(a,b)$ with $(a,b)=(1,v)$ or $(v,1)$ on the two Duffy triangles. The area factor is $h_o h_s u$, the distance is $u\rho$ with $\rho=|a d_o-b d_s|$, and the linear shape-function products are combinations of $1,u,u^2$. The angular variable $v$ retains the solver's 20-point rule or the requested higher order. The stock P1 rule uses 800 samples per eligible pair at order 20. The candidate has 40 angular points, each with a short series. The reduction in sample points is not an end-to-end speed estimate.

At each angular point define $c_m=(-k^2\rho^2/4)^m/(m!)^2$, $q=1/(2\pi)$, $L=q[\log(k\rho/2)+\gamma]+i/4$, and $H_m$ the harmonic number with $H_0=0$. The small-argument expansion of the solver's outgoing Green function is

$$
G(u\rho)=\frac{i}{4}H_0^{(2)}(ku\rho)
=\sum_m c_m u^{2m}\left[L-qH_m+q\log u\right].
$$

For $p=0,1,2$ and $d=2m+p+2$, integrating $u^{p+1}G$ term by term gives $c_m(L-qH_m-q/d)/d$. The source normal derivative uses $-\widehat{r}\cdot n_s\,G'$ and the observation derivative has the opposite sign and its own normal. With $e=2m+p+1$, the corresponding term before multiplication by the signed projection divided by $\rho^2$ is

$$
c_m\frac{2m(L-qH_m-q/e)+q}{e}.
$$

The two triangle sums supply the four linear basis products in the physical endpoint order. These are analytic moments of a **truncated** series. No Bessel table is used for eligible radial moments. At an electrical length sum of 0.125, 0.5 and 1.5 the series includes orders 0–5, 0–8 and 0–12 respectively. The length criterion bounds the argument by the triangle inequality. The factorial tail bounds the scalar series truncation. It cannot bound angular quadrature error, cancellation or solution sensitivity.

## Boundaries

The Python adapter calls the compiled function only for positive-real-part, nonpositive-imaginary-part wavenumbers, identical endpoints, positive lengths and an electrical length sum at most 1.5. It retains the solver's graded angular treatment of acute pairs. Other panels, near gaps, unsupported arguments and polynomial orders keep their original implementations. The solver's normal checks, resource admission, inverse, reconstruction and sampling are unmodified. The adapter requires the existing array-geometry path. A nonfinite candidate block or native status failure sends the batch to the stock rule. Only a local research library and an in-process binding are used.

## Numerical checks

The candidate was frozen at 62f2efad before the full sweep. Randomized comparisons against the baseline cover 2,880 directed pairs. The second reference uses SciPy Hankel functions on a tensor product with $u=t^4$, independent shape evaluations and 48 radial points. It covers 54 directed pairs at multiple scales, with absorbing media and arguments on either side of series transitions. Two individual-layer calls per directed pair, 144 explicitly ineligible pairs and 40 concurrent batches check routing. Errors here are maximum entry differences normalized by the peak of the corresponding two-by-two block.

An initial test against a 48 by 48 reference exceeded a 1e-12 diagnostic target. At the same angular order, maximum errors versus independent integration were 2.59e-14 (single layer) and 1.04e-14 (normal derivative). With the higher angular reference the worst derivative block gave 1.250e-12 for stock and 1.252e-12 for radial. Order 40 in the candidate reduced the latter to 1.13e-14. This isolates a quadrature limitation shared by both order-20 paths. The check in integrals.py tests the radial direction at equal angular order, compares the two observed angular errors and separately tests order 40. The benchmark uses the original angular rule. No solver gate changed.

## Separate evidence on correction

[Previous row evidence](https://github.com/14cole/20261028_GRIM/blob/5f406a44b8b16bad78a5a83b045d41fa5391a842/results/rows.csv) gives 356 rows in list 140 of one 8 GHz airfoil, with two contiguous leaves of 178 rows. The paired validation draw uses the same row indices for both channels. The 26 TE and 48 TM rows above the scaled 1e-11 limit have a union of 48 positions, all in one leaf. Enumerating the two leaf draws gives 8,544 detections in 31,684 choices (26.97%). Both archived repairs reduced exceedances to zero here. This is exact for this one list under the stated draw. Other lists could trigger rejection and the experiment does not establish a system failure probability. A repair only after rejection is a recovery tactic with incomplete coverage. No live retry or change to validation sampling was introduced.
