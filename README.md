# G2D-0051 · Faster assembly at shared panel endpoints

**Advance to independent validation.** An isolated Linux prototype reduced median cold-process wall time by **11.4% in Automatic** and **9.0% with hierarchical compression** across eight families. All 16 per-case medians improved in each mode. Peak RSS was essentially flat. The gain comes from evaluating fewer integrals at shared endpoints, with no new solver choice or precision setting.

[Derivation and limitations](METHOD.md) · [Reproduce](REPRODUCE.md) · [Numerical audits](results/audit.csv) · [Pairs](results/timing.csv) · [Larger controls](results/scale.csv) · [Integrity checks](SHA256SUMS)

## What was measured

[Unchanged solver](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) · [Frozen scope](https://github.com/14cole/20261028_GRIM/blob/700d5633bcac2b4ccf37a02f3d124efafc9ef552/scope.txt) · [Prototype](https://github.com/14cole/20261028_GRIM/tree/62f2efad7afdb2e48aac9cd8298be32cbf50b9ba)

A shared piecewise-linear Galerkin routine integrates the logarithmic radial dependence analytically through a truncated Hankel expansion. The angular rule stays fixed. The same kernel covers straight touching panels in the dense and hierarchical paths. Acute corners, gaps, electrically long interactions, P2 and P3 retain their original treatment. The implementation is a local research library with an adapter. Product source, release libraries, memory forecasts, sampling logic and acceptance thresholds are unchanged.

Each request was one frequency, monostatic, 361 angles, two polarizations, Automatic RHS compression, one CPU thread and 2 GiB solver allowance. The paired panel had 1,331–2,127 unknowns. Automatic selected dense on these cases. The second experiment forced hierarchical compression on the same inputs. Pair medians are computed per geometry, then per family, then across families. Negative values mean a reduction. The four concurrent lanes use separate logical CPUs on one Linux machine. These measurements include fresh launch and imports, exclude GUI and file export, and cannot establish desktop throughput.

| Geometry and material family | Automatic wall | Compressed wall | Automatic assembly | Compressed assembly |
|---|---:|---:|---:|---:|
| Perfect conductor | −7.55% | −10.12% | −23.79% | −18.14% |
| Impedance boundary | −10.66% | −8.35% | −25.56% | −13.19% |
| Impedance sheets | −7.91% | −8.85% | −18.33% | −18.78% |
| Dielectric and magnetic | −13.11% | −13.26% | −35.02% | −24.40% |
| Coatings | −8.71% | −8.10% | −20.57% | −12.34% |
| Nested interfaces | −12.11% | −9.12% | −35.75% | −15.92% |
| Disconnected bodies | −14.44% | −8.82% | −35.05% | −14.30% |
| Sheet and dielectric | −12.66% | −13.18% | −21.88% | −19.83% |
| **Median** | **−11.39%** | **−8.98%** | **−24.67%** | **−17.03%** |

### Sensitivity and cost

| Metric | Automatic | Forced hierarchical |
|---|---:|---:|
| Wall, airfoil omitted | −11.62% | −8.98% |
| Wall, second family members only | −10.97% | −8.95% |
| Wall, leaving each family out | −12.11 to −10.66% | −9.12 to −8.85% |
| Sum of 48 baseline → candidate process times | 320.85 → 285.55 s | 435.40 → 389.05 s |
| Faster wall pairs | 45/48 | 47/48 |
| Solver time | −13.55% | −10.78% |
| Faster assembly pairs | 48/48 | 48/48 |
| Factorization time | −1.59% | +1.74% |
| Peak RSS | +0.04% | −0.01% |
| Largest per-case median RSS increase | +1.55% magnetic | +3.29% prism |

Assembly is the solver's operators timer for dense and hmatrix_assembly for hierarchical. The latter is present on all 96 hierarchical runs. The outer compressed_assembly timer was absent on 12, so it was excluded throughout. The corresponding compressed operators timer alone fell 19.85%. Timers overlap. The factorization algorithm did not change and has no consistent gain. Reported sums are process seconds accumulated across runs. The [paired observations](results/timing.csv) include four overlapping originals, whose replacements are used in the primary table. The [individual medians and ranges](results/cases.csv) retain variability. One replacement shield pair was 44.6% slower end to end despite 11.2% faster assembly. We repeated the four affected Automatic cases twice more as a [separate check](results/additional.csv).
The five-pair wall medians were −9.76% notch, −8.83% fin, −11.58% shield and −9.19% lip. The initial three-pair medians remain the basis of the table.

## Accuracy and physics

The primary and stress collection has 31 cases, each with 722 returned complex fields per method. This includes the 16-case panel, nine stresses, four additional geometrically deformed material cases and two cylindrical meshes. Every audited solution batch was multiplied by the original identical-mesh dense operator with direct incident columns. Peak field errors use one reference peak per polarization. Physical and equilibrated backward-error limits remain 1e-12. The field comparison target remains 1e-10. The stricter external audits are distinct from the solver's sampled release checks.

- **Automatic** passed all 22,382 comparisons on both implementations. Candidate maxima were 1.58e-14 physical, 3.21e-14 equilibrated and 5.80e-13 field. Across this set the worst magnitude and phase differences from dense were 2.95e-11 dB and 1.23e-10 degrees. The weakest field was about −52 dB of peak. This does not test a −80 dB null or establish an engineering tolerance.
- **Forced hierarchical** passed all 11,552 panel columns. Candidate maxima were 3.11e-13 physical, 7.10e-13 equilibrated, 2.01e-11 field. Across all 31, numerical differences between the two compressed implementations reached 3.28e-13 of peak. Both had 2,701 equilibrated and 1,002 field misses in aggregate, with zero physical misses. The six affected cases were the two high-contrast inserts, finer backed body, finer nested insert and two cylinder meshes. No new field threshold crossings. Worst field discrepancy against dense remained 7.18e-9. These cases preclude a blanket accuracy claim. Standard-fit ranks, retained bytes, solved RHS counts and coefficient counts were unchanged in each case.
- **Existing weighted option** cleared both external thresholds in the four high-contrast insert and cylinder controls, 2,888 columns per arm. It increased retained storage relative to standard on each. No automatic promotion is supported by this subset. The P2/P3 controls used no candidate pairs and matched bit for bit.
- **Cylindrical series** for a lossy shell and a core with relative permittivity 100 gave worst relative errors 3.36e-4 and 8.45e-5 on 384 and 768 sides. All methods retained approximately second-order convergence. [Smooth asymmetric double interface](results/smooth.json) at 3 GHz gave 2.528e-4 relative field error against a separate equivalent-source calculation on both implementations. Two source grids agreed to 7.22e-15. Mesh error dominates both comparisons.
- **Bistatic checks** used eight 24 by 360 direction grids with VV and HH. The worst candidate change was 2.16e-14 of peak. Largest reciprocity defect was 2.54e-4 on disconnected bodies, already present on the original mesh. With the solver amplitude convention, compare mean squared amplitude against four times the imaginary forward amplitude. Lossless PEC departed from unity by at most 1.76e-6. The seven passive controls gave ratios from 0.266 to 0.959. [Power and reciprocity](results/bistatic.json)
- **Regression** passed 188 tests each on stock and candidate. The candidate processed 170,252 eligible pair visits during the suite. [Independent kernel checks](results/kernel.json) isolate a shared angular-rule limitation around 1.25e-12 on one derivative block. Keep this visible in future angular refinement work.

## Size transfer

Three additional higher-frequency hierarchical cases were checked against the original direct dense reference. Each used one pair under shared load. Timings include solution capture and are exploratory. No new field misses and no residual misses were observed here.

| Shape | Unknowns | Solver seconds, original → candidate | Candidate field error | Field misses, original → candidate |
|---|---:|---:|---:|---:|
| Warped magnetic body | 4,964 | 17.72 → 15.96 | 2.01e-12 | 0 → 0 |
| Warped impedance-backed coating | 4,756 | 32.35 → 29.56 | 1.52e-10 | 37 → 37 |
| Separated sheet and dielectric | 5,005 | 36.71 → 33.26 | 1.76e-11 | 0 → 0 |

The largest candidate-to-stock field difference here was 3.99e-13 of peak. The same 37 coated-body observations exceeded the external 1e-10 target both times. This is a reason for further compression work even though assembly can proceed to review independently.

## Disposition

Prioritize the shared assembly kernel for clean-room verification on independent geometries, especially uneven panel lengths and nearly acute corners, and native Windows timing before any production work. Next measure 15k–30k orders, multi-frequency application latency, concurrency, recovery and non-airfoil sweeps. The saved work scales with touching pairs. Factorization and distant interactions can dominate at larger sizes. Do not extrapolate these percentages to large sweeps.

Keep compression repair separate. The [prior-list replay](results/replay.json) shows that one random row per leaf would observe a known defective interaction only 26.97% of the time. Repair after rejection can recover detected cases, but cannot ensure coverage. Preserve the current controls and all existing engineering holds. No review of this prototype by an independent agent has been recorded.
