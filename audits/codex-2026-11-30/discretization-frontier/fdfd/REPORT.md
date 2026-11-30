# Cartesian frequency-domain finite differences

A sparse local grid can solve both polarizations and reuse one factorization per polarization across 180 monostatic excitations. On the tested coated polygons it needed hundreds of thousands of grid unknowns to attain roughly half-percent field error. The shipping boundary solver reached about 0.03% with 393 unknowns in its largest system. This weighs against a general migration to this low-order volume method for homogeneous regions.

## Experiment

At 2.5 GHz the two geometries have an off-center PEC core inside a lossy magnetic coating. One has a minimum thickness of 14.769 mm, the other 0.800 mm. They share the identical 10 exterior and 8 interior straight edges with the prior independent studies. The coordinate files define the geometry exactly. We solved TE and TM at 180 full-circle monostatic angles. Each run reads the file, discretizes it, builds sparse matrices, checks the batch solves, projects the complex fields, and writes them. The GHOST benchmark also charges Automatic its mesh search and native export. Each job starts a fresh process. Numerical times exclude importing dependencies. All jobs requested one compute thread. The shared Linux host adds noise to individual timing comparisons.

Our five-point stencil uses the respective divergence coefficients 1/epsilon and 1/mu, and mass coefficients mu and epsilon. Air is terminated with a coordinate-stretched cubic PML. The free lattice plane waves satisfy the discrete dispersion relation. Dielectric face flux, cell volume and PEC boundary handling are explicit in the source. The staircase baseline assigns materials by cell center. The interface-aware version computes polygon cell areas and open face lengths for TE, and uses Shortley–Weller distances from actual pierced edges for the TM PEC boundary plus harmonic material coefficients. It remains a low-order approximation to fields across the cuts. Increasing absorber width and clearance separately exposed the smaller sensitivity to truncation of the exterior.

| Coated polygon | Method | Unknowns per system | Maximum TE / TM difference from reference | File to fields | Peak RSS |
|---|---|---:|---:|---:|---:|
| Asymmetric | GHOST Standard Automatic | 393 | 0.0328% / 0.0280% | 3.03 s | 118 MiB |
| Asymmetric | Grid, 192 free-space points/wavelength | 344,425 | 0.542% / 0.109% | 40.00 s | 1,773 MiB |
| 0.8 mm gap | GHOST Standard Automatic | 393 | 0.0306% / 0.0179% | 2.60 s | 119 MiB |
| 0.8 mm gap | Grid, 192 free-space points/wavelength | 344,425 | 0.478% / 0.073% | 29.07 s | 1,534 MiB |

The grid entries include geometry-aware coefficients and reduced incidence loads. At 72 points per wavelength, the staircase TE discrepancy on the ordinary coating changed from 14.37% to 10.02% with a grid translation. The geometry-aware calculation gave 1.45% and 1.29%. For the narrow coating, the same pairs gave 10.25% / 7.09% and 1.22% / 1.07%. The sequence was nonmonotone on some channel/mesh/phase combinations. A material interface represented in the right location can still have its fields poorly resolved.

## Reusing angular information

The discrete equivalent surface carries both the excitation and its matching observation. For air operator A₀ and a diagonal mask X enclosing the body, b = (A₀X − XA₀)e for a discrete incident plane wave e. The scattered monostatic field of the coupled grid operator A can be recovered as bᵀA⁻¹b − (Xe)ᵀb. The transpose is unconjugated under the outgoing-wave convention. We independently evaluated the field from volume contrast as a sign and normalization check. Availability of this surface transfer does not require any past-job data.

At 72 points/wavelength the two-ring surface had 532 nodes. Compressing its 180 incoming loads required 39 columns at a measured load defect of 3.1e−14 or smaller. The corrected sources reproduced the volume-derived fields within 2e−10 of peak on both bodies. At that density the three measured wall times for the ordinary geometry were 4.08 s for original contrast, 3.76 s for direct surface, and 2.56 s for compressed surface. The corresponding gap runs were 3.70, 3.69 and 1.55 s. This helps the sweep phase. It has no effect on physical error at a fixed grid or the cost to factor the grid.

## Reference and reproduction

The primary reference uses the exact original edges and fine GHOST P1 at 2,340 panels. Its difference from separately assembled P2 is at most 7.8e−6 of channel peak for these fixtures. The references are from the earlier coated-interface audit, commit 2508753, and are reproduced here under refs/. Signed and complex values, including phase, contribute to each maximum. The two GHOST refinements provide an empirical numerical reference. No per-angle amplitude/phase alignment was used.

On Linux, install NumPy and SciPy and use the GHOST release requirements for the shipping comparator.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sh run_suite.sh fresh-volume-runs
sh run_surface.sh fresh-surface-runs
python shipping.py /path/to/GRIM asymmetric fresh-stock-asymmetric
python shipping.py /path/to/GRIM near_gap fresh-stock-gap
python verify.py
```

The archived checks include the pre-declared matrix of two coordinate origins and alternate PML sizes, controls with identical free-space material and zero obstacle, and source-identity checks for both channels. For a new run set, use new output paths. The general material-region implementation in the neighboring airfoil study is independently cross-checked against the same asymmetric problem.
