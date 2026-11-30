# Fresh component-map decisions on all six review jobs

The rule in PLAN.md was recorded before inspecting reference fields. The incoming handoff had already disclosed the earlier ladder and summary. I read its local map implementation, ran all 14 prospectively declared case/target workers, then scored. Each worker imports Claude's original local Nyström map builder. Our independent code parses each submitted polygon, couples the scaled local maps, and implements a different decision rule. The separate whole-cluster Galerkin comparison does not use that local solver. Disk centers and radii use the original bounding boxes and vertices. Repeated translations of the same shape share response maps inside one worker only.

At each spatial level the worker constructs both maps up to angular degree 40, using all incident harmonics, then slices the central rows and columns for smaller degrees. It computes three changes independently: each of the last two successive angular changes at fixed spatial discretization, plus the change between the last two local discretizations at identical angular order. A publication requires all three changes in both polarizations to be below one third of the target. Change is the maximum absolute complex difference over all 180 angles divided by the smaller of the two peaks of the same polarization. Local (Gauss order, corner depth) steps are (5,4), (7,8), (9,12), (10,15); angular degrees 8, 12, 16, 20, 24, 32, 40. The first qualifying combination wins. Overlapping enclosing disks refuse before assembly. This research screen admits aligned errors and blind residuals in principle.

## Outcomes on the locked ladder

**At 1e−3 all six in-domain cases published correctly. At 1e−4 five published correctly and the rotated near pair refused.** Both outcomes were verified against the supplied monolithic numerical reference and against fresh, high-order Galerkin fields on the identical literal edges. Both overlap controls refused before projection. This is one additional supported case at 1e−3 compared with Claude's L≤16 ladder. The benchmarks retain small-cluster, corner and electrical-size limitations and furnish no accuracy theorem.


### Target 0.001

| Geometry, GHz | Decision (q,d,L) | Time / MiB | TE/TM vs Claude monolithic | TE/TM vs independent cubic Galerkin |
|---|---|---:|---:|---:|
| rep3, 5 | correct (7,8,16) | 0.98 s / 83 | 9.84e-07 / 1.31e-06 | 1.16e-06 / 1.21e-06 |
| uniq3, 5 | correct (7,8,16) | 3.02 s / 92 | 5.38e-06 / 4.73e-06 | 6.26e-06 / 4.33e-06 |
| mix5, 5 | correct (7,8,16) | 2.30 s / 93 | 3.75e-06 / 5.6e-06 | 4.41e-06 / 5.06e-06 |
| near, 5 | correct (7,8,40) | 3.06 s / 83 | 1.54e-05 / 1.07e-05 | 1.53e-05 / 1.07e-05 |
| cluster7, 5 | correct (9,12,16) | 24.42 s / 273 | 4.3e-07 / 4.4e-07 | 3.31e-06 / 1.6e-06 |
| cluster7, 10 | correct (9,12,16) | 36.12 s / 289 | 2.43e-07 / 2.56e-07 | 2.13e-06 / 9.83e-07 |
| overlap, 5 | enclosing disks intersect | 0.47 s / 53 | — | — |

### Target 0.0001

| Geometry, GHz | Decision (q,d,L) | Time / MiB | TE/TM vs Claude monolithic | TE/TM vs independent cubic Galerkin |
|---|---|---:|---:|---:|
| rep3, 5 | correct (9,12,16) | 2.85 s / 147 | 1.32e-08 / 1.72e-08 | 1.89e-07 / 7.69e-08 |
| uniq3, 5 | correct (9,12,20) | 8.75 s / 183 | 1.12e-07 / 9.58e-08 | 9.98e-07 / 3.05e-07 |
| mix5, 5 | correct (9,12,20) | 13.93 s / 190 | 8.71e-08 / 1.14e-07 | 7.52e-07 / 4.29e-07 |
| near, 5 | budget exhausted | 11.93 s / 234 | — | — |
| cluster7, 5 | correct (9,12,16) | 66.00 s / 273 | 4.3e-07 / 4.4e-07 | 3.31e-06 / 1.6e-06 |
| cluster7, 10 | correct (9,12,20) | 87.12 s / 289 | 2.42e-07 / 2.56e-07 | 2.13e-06 / 9.83e-07 |
| overlap, 5 | enclosing disks intersect | 0.35 s / 54 | — | — |

The response fields are complex amplitudes for 0 through 358 degrees in steps of 2, without any scale or phase alignment. Wall time and peak RSS include one fresh worker from launch through final NPZ export, with all six qualified gate operations, where needed, all local rebuilds and all modal recouplings. Process-tree RSS was sampled every 10 ms. The independent lightweight monitor is excluded as it does no numerical work; peak self-RSS from the worker is also retained for comparison. The original jobs each used 2 BLAS threads. Ours used 1 thread with other studies sharing four CPU equivalents, so a ratio of our time to Claude's is not a controlled benchmark. At target 1e−3 the rep3 result took 0.98 s when three identical components shared one local map at each spatial level. The two seven-unique-body jobs took 24.42 and 36.12 s compared with Claude’s archived shipping observations of 1.5 and 2.5 s. Their CPU times on our host were 23.9 and 34.2 s, supporting the local-work conclusion despite different contention. The tight 5 GHz case produced the identical selected resolution and had 30.3 CPU s versus 66.0 wall s. No general timing gain for these small nonrepeating assemblies follows. Qualified comparisons to shipping on larger repeating workloads are a separate study.

## The rotated nearly touching disks

The first successful rotated-near decision came at angular degree 40, spatial order 7/depth 8, and 3.06 s / 83 MiB. The enclosing disks are separated by 1.01 mm, about 2% of their diameter. The selected fields differ by 1.54e−5 TE / 1.07e−5 TM from the independent monolithic system. For the tight target the frozen rule reached its final budget and refused after 11.93 s / 234 MiB. Its last field already had 1.61e−5 TE / 1.04e−5 TM error. Its last local TE change was just 1.28e−8; its two angular changes were 1.64e−4 and 7.61e−5, both above the 3.33e−5 decision threshold. These data distinguish a conservative refusal from a physically inadequate field.

After observing that refusal, before scoring its physical fields, I prescribed a separate single-job follow-up at larger angular degree and held its two local resolutions fixed at (7,8)/(9,12). With the same two-angular-step and one-local-step criterion, it first qualified at **L=56**, yielding **6.15e−6 TE / 1.31e−6 TM** error. L=80 yielded 8.43e−7 / 2.47e−7. Both sides agree on the basic mechanism: near at L16 differs by 5.02e−4 TE / 1.42e−4 TM at order 9/depth 12. The rotated pair keeps its literal edges; the representation requires more angular harmonics as these bounding disks approach contact. The follow-up generated all ten angular levels through 80 in one process at 17.14 s wall / 6.95 CPU s / 164 MiB after imports. This extra diagnostic is separate from the prospective decision and charged cost. Angular refinement does not justify translating across overlapping enclosing disks.

## Reference independence and limitations

Claude's finest monolithic Nyström (12,16) supplied the physical comparison except cluster7, whose finest field was (10,14). That solver shares local kernels and the interior constraints with the component code. I separately constructed cubic Galerkin reference meshes on all six cases at six base panels/free-space wavelength with seven layers of dyadic corner grading and at ten with ten layers. Both use fresh shipping GHOST Dense, strict residual/condition gates and explicit 180-direction output. The two native P3 meshes differ by at most 4.15e−5 across these cases. The finer cubic fields and Claude's fine monolithic fields differ by at most 2.90e−6 in either channel. Each published field is in budget against each of them. Closely ranked sub-1e−6 errors should be read in light of this spread. The two native meshes are meant as cross-code verification, not as claims of exact solutions. Every literal native input, angular array and quality record is under native/. Additional independently meshed P2/P3 runs are available in the sibling replay study. The 14 consumed worker receipts and all evaluated complex fields with the acceptance intermediate quantities are under results/.

Every fitted default TE observation was inside its corresponding polygon in this suite. This is a geometrical check; all-interior observations still have the previously demonstrated resonance blind spot. Calling Claude's unmodified tmap.solve on the same two accepted rep3 and near jobs reproduced our separately coupled nested-map fields within 1.71e−15 of peak. The plan, source, geometry SHA and exact thresholds are retained. The costs do not include references used offline to judge the result, which would not be available during a user solve. No Windows or physical 32 GB test was performed.

## Decision and reproduction

Retain the disjoint-disk geometric refusal. A bigger angular cap can serve the close-but-admissible pair. A fixed low angular cap as a general limit would reject useful cases; increasing angular order on every component also has a cost. For additional research, let an angular failure with stable local resolution extend only that angular range using the same local factors. Keep a hard budget and accrue the cost before comparing to shipping. A product change for the small nonrepeating clusters is unsupported by this study.

Run from this directory, using a clean archived copy for fresh experiments.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python run.py /path/to/claude-8cb6a60 /path/to/main-394f782
sh native.sh /path/to/claude-8cb6a60 /path/to/main-394f782
python integrity.py /path/to/claude-8cb6a60 /path/to/main-394f782
python score.py /path/to/claude-8cb6a60
python near_extension.py /path/to/claude-8cb6a60 /path/to/main-394f782
python near_score.py /path/to/claude-8cb6a60
```
