# Testing the band integrals

## Scope

Every solve in R2 uses the same physical surface and the same triangles. Each solve within a given basis uses the same degrees of freedom. Only the band to band electric field matrix changes. [The base rule](../../PO_REVIEW_15/R1) and [the higher rule](finer.py) use the original external kernel, with the latter increasing the integration order everywhere. The [direct integrators](pairs.cpp) and [radial moments](edges.cpp) use a different change of variables and integrate the full outgoing kernel without static subtraction.

The distance ratio is the centroid separation divided by the sum of the maximum vertex radii about each centroid. The underlying kernel selects the same pairs at both orders.

|Ratio|Term|Base|Higher|
|---|---|---|---|
|At least 2.6|Full kernel|7 points per triangle, degree 5|12 points per triangle, degree 6|
|1.15 to below 2.6|Full kernel|5 × 5 per triangle|6 × 6 per triangle|
|Below 1.15|Kernel after subtracting the static part|5 × 5 per triangle|6 × 6 per triangle|
|Below 1.15|Static part, averaged over both orders of the triangles|Analytic inner moments and 12 × 12 outer|Analytic inner moments and 16 × 16 outer|

We leave the coincident-point limit of the subtracted kernel at −ik before the factor 1/(4π). The incident field retains 5 × 5 integration. The mixed interaction with the round body keeps its source map and the same modal Green functions. [The field driver](project.py) stores all four unprojected sectors for subsequent changes to the current space or matrix. [The check](check.py) reconstructs the wall and fin triangles, compares every coordinate, verifies the triangle rule moments and checks the 168 flux locations and the interpolation matrices.

## Independent local integrals

With unit edge flux, the unsigned local 3 × 3 block for triangles A and B has entries

```
E{ [ (x − A_i) · (y − B_j) / 4 − 1/k² ] exp(−ikR) / (4πR) }
R = |x − y|
```

Here x and y are independent uniform points on the two triangles before the change of variables. A_i and B_j are the vertices opposite the corresponding edges. Each formula below integrates the normalized area product. The weights sum to one across its regions. The transformations place each possible singularity on a boundary, and the Jacobian supplies a compensating radial factor.

**Coincident triangles.** The difference of two barycentric coordinates has zero sum. Select its one positive entry r and two negative entries −rs and −r(1−s), then include the opposite signs. Each of these six regions has measure 2r(1−r)² dr ds. Add the positive and negative parts separately to a shared translation (1−r)W with W uniform on the triangle. Its mean is the centroid multiplied by (1−r). Because R ignores this translation, we can evaluate the dot product at the mean and add (1−r)² times the triangle variance. This variance is the sum of the three squared distances to the centroid divided by 12.

**Shared edge.** Align both polygons at O and O+e, with opposite vertices O+P and O+Q. In the region where x has the larger barycentric coefficient on the second vertex, use

```
x = O + (t + us)e + u(1−s)P
y = O + t e + vQ
(u,v) = (r,ra) or (ra,r)
0 ≤ t ≤ 1−r
```

Add the opposite region by exchanging the roles of the triangles. The parameters r, a and s run from zero to one. After integrating out t the weight is 4ur(1−r). Evaluate t at (1−r)/2 and add (1−r)²|e|²/12 to the dot product. In the faster all-edge evaluation the dot product after this correction is a quadratic in r, so only three radial moments are needed for each pair of angular coordinates. The independent sample calculation evaluates the dot product at every radial node.

**Shared vertex.** Take each point's distance fraction from the common vertex to its opposite side. Split the two fractions into (r,ra) and (ra,r). Their joint weight becomes 4r³a in each region, using a uniform interpolation variable on each opposite side.

**Disjoint triangles.** Use the same two radial fractions independently, with product weight 4uv and a uniform interpolation variable on each opposite side. These serve as controls on the two distance cutoffs and the far rule.

## Coverage and stopping tests

[The 38 local samples](samples.csv) use geometry alone. Take the first triangle from 0° to 45° and sort by panel index to suppress duplicates. Keep ratios up to 2.7. Include wall pairs, wall with fin and fin pairs. Within each applicable class take the median and largest stretch. Stretch is the larger of the two longest squared side lengths divided by twice the respective triangle area. The classes are self, shared edge, shared vertex, disjoint below 1.15, disjoint from 1.15 to below 2.6 and disjoint at or above 2.6. There are no mixed self pairs. Add the nearest pair on either side of both cutoffs. The four extra samples test the integration on each side separately. The physical pairs differ across a cutoff.

All local relative errors divide the Frobenius norm of the block difference by the norm at the finer direct order. Each integral advances until successive direct orders agree to 10⁻⁸ in the sample or to 10⁻⁹ for the exhaustive self and edge passes. The verifier checks that every block meets its target, including those that reached the largest available order. Compare the full complex [sample blocks](samples.npz), [self blocks](self_blocks.npz), [edge blocks](edge_blocks.npz) and [base edge terms](base_edges.npz). Order agreement estimates repeatability. It cannot certify the exact integral.

|Pass|Gauss orders tried in sequence|
|---|---|
|Self|24, 48, 96, 144, 216|
|Shared edge in the sample|20, 32, 48, 72, 108|
|Shared vertex or disjoint in the sample|16, 24, 36, 48|
|All shared edges, angular × radial|16 × 10, 24 × 12, 36 × 14, 54 × 16, 81 × 18, 122 × 20|

## Effect on the complete system

The Schur complement subtracts a term involving the two round ends and their coupling. All its inputs remain fixed. Thus a band update D passes directly into the reduced matrix. [The update](diagonal.py) applies each local block difference with the two edge orientation signs. Each shared-edge pair also contributes its ordinary transpose in the opposite order. The update checks a random complex bilinear contraction against the local blocks, tests transpose symmetry and verifies that the correction commutes with rotation. In sector j we add Uⱼᴴ D Uⱼ to a private copy before applying the current basis. Every current and field is solved again. No prior currents enter the right hand side.

[The replay](replay.py) compares the common inputs including both complex drives, then reconstructs the change of matrix entries from the four saved Schur complements. It separately builds the same entries on the full mesh with the two unmodified kernel calls. It includes every local flux combination from the 38 samples, all 168 root diagonals, root cross links and a fixed stride across the mesh. This checks signs and sector indexing on an assembled difference, independent of the local accuracy comparisons.

Only self and shared-edge terms get the direct substitution everywhere. Shared-vertex pairs and other pairs retain the indicated base or higher rule. Comparing the two results after both substitutions isolates their combined effect. No absolute error bound follows from any two rules on the same discrete geometry.
