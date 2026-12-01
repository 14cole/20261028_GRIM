# Sharing a factorization between Automatic's polynomial candidates

**Leave this as an algebraic option. The experiments do not support productizing it as a general speed optimization.** Automatic's same-panel P2 and P3 spaces are nested. GHOST already reuses near-interaction moments, and the opt-in `GHOST_POLYNOMIAL_PAIR=auto` can derive the coarse regional TE operator from the fine one (`twod/assembly/polynomial_pair.py`). The alternative tested here carries that idea one step further by reusing the coarse LU factor in the fine solve. It requires no retained past solves. This work was on Linux, baseline `3087561`.

## Complete certified solves

The fixtures are a 0.50 m asymmetric six-sided bulk dielectric with complex permittivity 2.1−0.12i and permeability 1.04−0.02i, and the same boundary with an asymmetric coated conductor core. Both specify 21 panels per controlling local wavelength. Each fresh Standard certification included 180 monostatic angles from 0 to 358 degrees, both polarizations, one thread and Dense factorization. The cubic-candidate systems have 768, 1,848 and 1,044 unknowns per polarization, respectively.

| Geometry | Frequency | Whole job (s) | Both coarse LU calls (s) | Share |
|---|---:|---:|---:|---:|
| Bulk dielectric | 5 GHz | 2.62 | 0.019 | 0.74% |
| Bulk dielectric | 12 GHz | 6.36 | 0.190 | 2.99% |
| Coated conductor | 5 GHz | 3.37 | 0.040 | 1.18% |

These are one-run stage measurements, not timed A/B speedups. They bound savings from eliminating the two explicitly timed coarse LU calls alone. They do not bound mesh redesign, assembly reuse, RHS solve reuse or larger systems on other machines. The opt-in operator projection applied only to TE in the coated case; on the single-material cases GHOST recorded no compatible regional operator request. Certified fields with and without this option were byte-identical on all three inputs. An attempted 12 GHz coated solve hit the shipping condition gate on both coarsening paths (estimates 1.49 million and 1.41 million vs a limit of one million); it did not produce a certified field. A nested factor cannot make that gate optional.

## Real system and all 180 right-hand sides

For the eligible coated-body TE operator, the cubic system had 1,044 unknowns. A sparse prolongation P embeds the 696 quadratic unknowns. Complete it with 348 coordinate columns Z chosen to make T = [P, Z] invertible. The top-left block of Tᵀ A₃ T is C = Pᵀ A₃ P. Factor C once. With off-diagonal blocks B and D and bottom-right block E, the remaining system has matrix E − D C⁻¹ B. The solution maps back with T. Material junctions that give incompatible trial/test maps require different work; the existing eligibility checks exclude these systems from this projection.

The script captured the physical cubic matrix, prolongation, actual P2 and P3 excitation arrays from the shipping solver. The maximum difference between the coarse RHS and Pᵀ b₃ was 5.17e-16 of peak. The fine Schur solution differed from independent direct LU by 4.59e-13 of peak solution magnitude, with largest per-column true residual 1.40e-12. Supplying both projected and actual coarse right-hand sides separately gave the same level of agreement.

Five rotated-order in-process comparisons on one thread gave median CPU times of 0.187 s for independent coarse and fine factors and solves, 0.164 s for the Schur route reusing the coarse solved RHS, and 0.180 s when two coarse solves explicitly preserve both RHS arrays. Common projection excluded from all three. These are linear-algebra microbenchmarks on the captured matrix. They exclude mesh selection, projection and storage admission, condition estimates, far fields and field convergence. Both full-space solves in the product retain independent quality checks. A production implementation would also have to accommodate equilibration, restricted pivot ordering, conditioning and memory peaks from the retained factors and transformed blocks. There is no measured end-to-end speedup, automatic memory reduction, accuracy certificate or proof for arbitrary geometries.

## Reproduction

Use an empty output directory per run and one BLAS and assembly thread. A thin clone/export containing `tools/GHOST` suffices. The field files and profiles accompany the source. The matrix and RHS capture can be regenerated.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python measure.py "$MAIN" slab 5 results/slab5
python measure.py "$MAIN" slab 12 results/slab12
python measure.py "$MAIN" coating 5 results/coat5
python measure.py "$MAIN" coating 5 results/coat5-projection --project
python measure.py "$MAIN" coating 5 results/coat5-capture --capture
python schur.py results/coat5-capture results/schur.json
```
