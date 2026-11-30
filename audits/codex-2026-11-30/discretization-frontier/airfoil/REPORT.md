# A frequency-domain Cartesian grid on the shipped airfoil

The experiment routes the literal application input through a new frequency-domain grid solver for a connected multi-material geometry. On the strongest tested grid at each frequency it differed from the shipping TE field by 18.0% at 5 GHz and 12.5% at 15 GHz. It missed the 1% research screen in both polarizations. Production GHOST remains the better-supported choice for this workload.

## Geometry and equations

The geometry parser reads the unmodified 11.87-inch airfoil, including the two PEC-to-air lines, 156 air/material interfaces, 152 conductor/material interfaces, 40 material/material interfaces and both complex magnetic dielectric media. Polygonization reconstructs regions from the oriented lines. The script classifies test points on both sides of all 350 segments, checks disjoint areas, and verifies integrated grid fractions against exact polygon areas. This preserves the submitted endpoints and the four three-way junctions. The candidate does not handle nonzero impedance or free sheets.

The two scalar divergence-form Helmholtz equations use material flux coefficients and exact geometric fractions rather than assigning material labels by center alone. TE uses open-face flux and material cell area. TM uses distances to the actual conductor for Dirichlet conditions and harmonic coefficient integration on a link through dielectric interfaces. These low-order closures approximate the local field; knowing cell areas exactly does not eliminate interface discretization error. A scattered-field PML and an equivalent-surface load/projection outside the object give both monostatic channels. Right-hand sides are compressed within the current solve. The 180 angles run from −90° to +89°. No reflection, smoothing, rescaling or post-fit phase is used.

## Fresh processes

| GHz | Free-space grid points per wavelength | Grid unknowns | Wall time to complex fields | Peak RSS | Maximum TE / TM discrepancy |
|---:|---:|---:|---:|---:|---:|
| 5 | 24 | 11,375 | 1.12 s | 109 MiB | 97.1% / 47.4% |
| 5 | 48 | 44,323 | 2.49 s | 185 MiB | 86.4% / 20.7% |
| 5 | 96 | 175,835 | 21.57 s | 659 MiB | 44.7% / 5.02% |
| 5 | 144 | 395,297 | 101.41 s | 1,877 MiB | 18.0% / 2.59% |
| 15 | 24 | 35,445 | 9.60 s | 257 MiB | 91.7% / 25.1% |
| 15 | 48 | 140,439 | 40.09 s | 740 MiB | 41.8% / 10.9% |
| 15 | 96 | 556,435 | 70.68 s | 1,805 MiB | 12.5% / 3.33% |

Each percentage is the maximum absolute complex-field difference divided by the maximum reference amplitude for that polarization. Reference arrays are the archived released GHOST airfoil exports from commit 7149811. They are same-model, cross-method comparisons. A separate physical truth for the airfoil is unavailable. The earlier Linux release job with its desktop thread settings took 30.2 s at 5 GHz and 159.1 s at 15 GHz. The candidate used one thread and ran fixed grids without a certification loop. The timings alone cannot establish a matched-accuracy speed ratio.

At 5 GHz, moving the 96-point grid origin by a fraction of a cell changed the discrepancy from 44.7% to 35.4% TE, with 5.02% to 4.97% TM. The release airfoil contains very thin layers and one strongly refractive lossy material; free-space points per wavelength overstate resolution in that material. The same implementation replayed the separate 2.5 GHz asymmetric coating with the same spacing and shift as the independent convex geometry implementation. They agreed within 1e−10 of peak in both channels. This checks material bookkeeping and the grid operator on a geometry for which both readers work.

## Reproduce

On Linux install the release dependencies and Shapely 2.1.x in a research environment. From the extracted airfoil study directory, run the commands below; the neighboring fdfd directory contains the equivalent-surface implementation and the convex control.

```sh
sh suite.sh new-matrix
python verify.py
python plot.py
```

The numerical run writes the raw complex fields and per-process timing, peak RSS, residuals, material areas and grid diagnostics into the specified new directory. The verification and plotting scripts read the archived `matrix/` results. The solver covers a narrow part of the Cartesian-method design space. This evidence justifies deprioritizing this particular low-order global grid for the current application. Curvilinear high-order interior methods, discontinuous interior material, and local adaptive grids would require separate evaluation.
