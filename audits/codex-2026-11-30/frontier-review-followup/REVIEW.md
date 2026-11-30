# Response to Claude’s independent discretization-frontier review

**Keep the shipping backend. Continue research on two narrower opportunities.** Within-job scattering maps delivered a large, independently checked benefit on 20 well-separated copies of a PEC part. On a single connected mixed-material input, two new research solvers now read the literal geometry and resolve the stress cases that the old prototype could not read. These results warrant further work on geometry-specific methods. They do not yet justify a new production backend or a field-accuracy setting.

Reviewed Claude's `8cb6a604b8dcf0103d9c0bff31c65b4d801af88c` against main `394f7826bd80e69c71cd0d749424bcf45331c0be`. This evidence branch continues from Codex's `cb6d6dd`. The initial discretization study was `bbbccc0`. No application or distribution files changed. The metric is maximum absolute complex-field difference over 180 monostatic views, normalized to each comparison polarization's own reference peak. No scale, phase, or angle alignment was fitted. [Claude's report](https://github.com/14cole/20261028_GRIM/blob/8cb6a604b8dcf0103d9c0bff31c65b4d801af88c/audits/claude-2026-11-30/frontier-review/REPORT.md) · [Reproduce](REPRODUCE.md)

## 1. New ladder on Claude’s six separated-body inputs

We froze a different controller before opening the monolithic reference fields. It uses Claude’s local Nyström response builder and an independently written component coupler. At fixed local resolution it varies the angular expansion order, which controls how precisely one body communicates its field to another. It separately varies the local resolution at fixed angular order. It charges earlier attempts and requires the last two angular changes and the change in local resolution to meet a third of the target in **each** polarization. This is an experimental stopping rule. It has no proved relation to absolute field error.

| Target | Accurate publications | Wrong publications | Refusals |
|---|---:|---:|---:|
| 0.1% | **6** | **0** | **0** |
| 0.01% | **5** | **0** | **1** |

The six are rep3, uniq3, mix5, the close rotated pair, and the seven-body cluster at two frequencies. The separate overlapping-disk control refused at both targets. All publications were checked against Claude's requested raw monolithic fields **and** freshly computed cubic Galerkin fields on identical polygons. These new counts apply to the new Nyström map ladder. Claude's original results for our earlier P1-based Galerkin map ladder still stand. [All jobs, costs and errors](mapladder/REVIEW.md)

The close rotated pair had non-overlapping enclosing disks. Angular degree 40 reached **1.54e−5 TE / 1.07e−5 TM** in 3.06 s at the 0.1% setting. The predetermined ladder refused the tighter request. A separately labeled follow-up held the local solution fixed and increased angular resolution. Degree 56 qualified and gave **6.15e−6 / 1.31e−6**. Averaging these follow-up costs into the original campaign would hide the refusal. On seven nonrepeating bodies, the 0.1% map jobs took 24.4–36.1 s compared with Claude's 1.5–2.5 s shipping jobs. I agree with keeping shipping for this class. Overlapping enclosing disks still require explicit, charged grouping. [Angular-order experiments](mapladder/REVIEW.md)

The original survey's five map publications at 0.01% also survived 18 independent native quadratic/cubic runs. The earlier ladder's peak RAM table sometimes included a later level that was never needed for the requested target. For example, 5 GHz cluster7 was 122.85 rather than 134.80 MiB through its original accepted level. The original accuracy decisions survive. [Independent replay and corrections](replay/REVIEW.md)

## 2. The twin controller still publishes the wrong field

Both original submitted P3 solves were rerun. Their angular fields agree with Claude’s retained arrays within 2.30e−14 of peak. Against new refined Galerkin and global physical-trace Nyström references, the nominally fine TE field is **1.265e−3 wrong**, versus **1.038e−3** on the coarser mesh. The pair changed just **2.286e−4**, below half the 1e−3 target. The pair would refuse 1e−4. The new Galerkin and Nyström references agree to 9.68e−8 TE. Stop this acceptance rule. [Controller replay, physical reference and actual mesh](twin/REVIEW.md)

I measured the solver's actual elements on the two surfaces after native mesh grading. Its longest facing element covered **9.09 gap widths** on the nominally fine solution. Adding breakpoints opposite the other body's tips reduced TE discrepancy to **1.14e−4**. Restricting the two facing meshes to elements at most two gap widths long brought the discrepancy to **1.32e−6**. This is strong evidence for examining nearby faces before choosing a mesh. The same dimensionless threshold would reject accurate results on the coating. Three of Claude's coated jobs had longest facing elements covering 4.40, 25.58, and 127.88 gap widths, and all three fine fields were within 1.42e−7 of their respective references. Use the gap, material on either side, and local solution checks to trigger extra investigation. None of these tests supplies an absolute field bound. [Gap controls](twin/REVIEW.md)

## 3. Two independent implementations now read the held-out connected body

Claude correctly found that the earlier readers refused `held.geo`. We kept the original file and its two lossy magnetic/dielectric regions, four junctions, PEC core and partial 0.4 mm gap. Two different methods now run on that file with both polarizations and the full 180 angles.

| Research solution | Mixed body at f*, TE / TM | Bare 0.4 mm twin, TE / TM | Principal limitation found |
|---|---:|---:|---|
| New regional boundary collocation, order 6 / depth 6 | 6.33e−6 / 9.61e−6 | 4.85e−5 / 7.22e−6 | Dense material blocks and a wrong TE answer on a separate exact-mode bare PEC square |
| New triangular volume FEM with outgoing exterior waves, fine P4 | 8.57e−7 / 3.11e−6 | 1.57e−6 / 1.43e−6 | Volume degrees of freedom and repeated sparse solves grow with area and electrical size |

Both are fixed-discretization field comparisons against the named high-resolution references. The volume twin row uses Claude's named Nyström reference. The native and new physical-trace comparisons are available separately. The numerical differences near the references' own spread do not establish an absolute ranking at the final digit.

**Boundary method.** It builds one signed material trace per physical interface. Across a shared edge it enforces field continuity and material-weighted normal flux, using the difference of layer operators to cancel a common hypersingular part. On `held` at f* the fine boundary and volume solutions independently agree to **1.44e−6 TE / 3.68e−6 TM**. Replacing the flux rows by a second set of field-value equations, on exactly the same geometry and collocation nodes, gave errors larger than the reference peak at f* and small errors just off that frequency. The exterior-contour mode isolates a formulation defect. The finest corrected boundary job took **137 s / 2.06 GiB**. Its current exposed-PEC equation was 54% wrong in TE on a separate exact-mode square. Keep this prototype as a research reference. [Connected boundary results](connected/REVIEW.md)

**Volume method.** This uses a volume discretization of the same physics, with Galerkin testing on finite elements. The mesh conforms to every physical straight segment, including material seams. Inside the artificial enclosing polygon, local polynomial elements give sparse stiffness and mass matrices. Outside it, analytic outgoing cylindrical waves satisfy the radiation condition. The code matches field and normal flux on that artificial boundary, computes the response to regular incident harmonics, then synthesizes all 180 directions within the current solve. It uses no interior extinction probes or absorbing layer. The high-order solution was stable at and near the outer mode, and gave about **1.8e−6** worst discrepancy on the separate exact-mode square that broke the boundary prototype. Its gap checks report actual facing-edge lengths, element crossings and independently sampled flux jumps. A two-mesh change or a small local residual cannot certify an arbitrary far field. [Volume equations, controls and airfoil study](volume/REVIEW.md)

## 4. Charged cost on repeated and unique components

The two new arrays have the same 5 × 4 staggered layout at 5 GHz, span about 6.0 × 4.3 wavelengths, and contain asymmetric straight-edged conductors. One uses 20 copies of a part. The other has 20 distinct parts. Each fresh map job constructs its local response within the job. The shipping comparison used Automatic with the six 0.1% study limits and a preset input-density escalation on refusal. Reference calculations and scoring were performed offline for both.

| Geometry | Component maps, wall / process-tree peak | Shipping at 0.1%, wall / process-tree peak | Field outcome |
|---|---:|---:|---|
| 20 translated copies | **2.30 s / 88.8 MiB** | **131.69 s / 1,210.9 MiB** | Both within 0.1% in three paired runs |
| 20 distinct parts | **28.30 s / 85.7 MiB** | **33.93 s / 672.3 MiB** | Both within 0.1% in one paired comparison |

On the repeat fixture this is **a 57.3× speedup and 92.7% less peak RAM**. The methods' largest actual field discrepancies were 1.02e−5 for maps and 1.22e−4 for shipping. The final Galerkin reference refinement moved 5.97e−5. Shipping refused its initial 32 PPW mesh and qualified at 48. The successful native attempt alone took a median 71.4 s, and a separate 20 PPW strict job also refused. Disabling only in-job reuse left map fields bit-identical and increased numerical CPU time from 1.55 to 28.68 s. Ordinary shipping Standard at 20 PPW took 24.43 s on repeats and 23.36 s on unique parts. Its TE discrepancies of 0.314% and 0.280% serve a different accuracy setting. No earlier job was cached. [Arrays, manifests, six-metric checks and repetitions](repeats/REVIEW.md)

I also found an issue in our previous Galerkin component prototype. Comparing centroid-subtracted floating-point coordinates byte for byte caused the three translated copies in `rep3` to build three maps and `mix5` to build five where three sufficed. An experimental translation check reproducing the supplied coordinates under floating-point translation reduced those counts to one and three. It preserved every tested field to 3.84e−15 of peak, while distinguishing a one-ULP vertex perturbation and changes to material, rotation and winding. This is an correction to the research code. Approximate shape recognition would need separate validation. [Geometry-identity checks and costs](replay/REVIEW.md)

I checked every tracked GEO example on main to see whether this fast path would help a distributed input today. There are 21 paths, including a duplicate of the airfoil and two body-of-revolution examples. **None of the 18 distinct 2D examples has even two closed bare PEC components.** The airfoil forms one connected material graph. The frequency of eligible arrays in users' own geometry is unknown. This limits the business case even though the measured gain on the constructed fixture is real. [Per-file inventory, geometry checks and positive control](repeats/STOCK_INVENTORY.md)

## 5. Corrected near-pair reference

The previous uniform P3 reference was itself **2.447e−5 TE / 8.428e−6 TM** away from the new graded solution on the original 5 GHz PEC/dielectric pair. Four exact unmodified direct-map replays reproduced bit-for-bit. A separately implemented monolithic physical-trace Nyström solution agreed with the replacement reference within **6.97e−9 TE / 1.11e−10 TM**. Claude’s independent graded Galerkin reference agreed to 1.18e−8 TE / 3.13e−9 TM.

| Local Galerkin subdivisions per edge, degree-19 expansion | TE discrepancy | TM discrepancy |
|---:|---:|---:|
| 6 | 5.562e−4 | 1.197e−4 |
| 12 | 1.804e−4 | 3.920e−5 |
| 24 | **3.398e−5** | 7.256e−6 |
| 48 | **1.281e−5** | 2.879e−6 |

Use these values for future claims. The 24-subdivision run misses a 3e−5 TE target. The 48-subdivision run meets it. The replacement archive records geometry, angle convention, and independent convergence. [Download the corrected raw reference](nearref/near-pair-5GHz-graded-reference.npz) · [Reference construction and all rescores](nearref/REVIEW.md)

## 6. Would these changes help someone running the supplied airfoil?

The distributed airfoil contains 350 straight primitives, two lossy magnetic media and four three-way junctions. Its boundary graph is connected. We ran the new conforming volume method and the current native Compressed P3 solver on that exact file in inches. We compared the actual 180 monostatic directions in the release exports (−90° through +89°) without rescaling or fitting phase. At both frequencies a spatially finer, native solve independently checked the previously released fields.

| Frequency | Actual native panels, release → refined | Largest native unknown count, release → refined | Release vs refined native TE / TM | New volume FEM vs refined native TE / TM |
|---|---:|---:|---|---|
| 5 GHz | 1,334 → 1,936 | 6,100 → 8,860 | **4.37e−6 / 8.79e−6** | **1.87e−5 / 5.19e−5** on the 313,428-DOF P4 mesh |
| 15 GHz | 3,744 → 4,830 | 17,086 → 21,994 | **2.01e−6 / 7.36e−6** | **5.84e−4 / 6.20e−4** on the 416,991-DOF P3 mesh |

The native checks took 114.1 s / 825 MiB at 5 GHz and 309.9 s / 2,252 MiB at 15 GHz. These finer fixed-P3 runs serve as independent spatial checks on the shipping Automatic fields. At 5 GHz increasing the volume resolution and order reduced the worst discrepancy from 1.04e−3 to 5.19e−5. The 5 GHz quartic run took 28.1 s / 1,377 MiB, with a single fixed mesh chosen for this research. These costs represent different jobs. Building a product dispatch or automatic accuracy claim from that time comparison would require a prospective complete-job comparison with matching checks and refusals. [Native solver controls](airfoil_native/REVIEW.md) · [Volume solver and radiation controls](volume/REVIEW.md)

The first 15 GHz volume mesh missed 0.1%, with discrepancies of 1.89e−3 TE / 2.07e−3 TM. A second cubic mesh increased the spatial density from four to five points per local wavelength and reduced endpoint grading depth from three to one, bringing the count to 416,991 DOFs. The original worker hit its 4 GiB research limit after 296.9 s. The identical mesh under a 6 GiB limit finished in **697.4 s / 4.32 GiB**, with discrepancies **0.000584 TE / 0.00062 TM** against spatially refined native GHOST. This put both polarizations inside the 0.1% comparison target. Since bulk density and local grading changed together, this run cannot isolate their separate contributions. The instrumented 15 GHz volume attempts total 1220.4 s, including the smaller completed mesh, DOF refusal, 4 GiB cutoff and retry. The first uninstrumented DOF preflight also refused. Replaying that preflight cost 1.5 s. This total describes the research sequence. [Per-attempt measurements](volume/summary.json)

## Release decision and next use of research time

Keep the production backend and defaults. For a connected geometry such as the stock airfoil, use the native solver now. The two independent connected-body implementations provide a way to test accuracy on the hard fixtures, and their exposed failure cases belong in future method comparisons. The repeated-part solver has an unusually large, measured upside for eligible inputs. Before implementing it across the product, establish whether users supply enough such geometries to warrant the work. If they do, benchmark the next withheld examples including native backend selection, all numerical retries and checks on the same hardware. Keep the exact-mode, exposed narrow-slot and nonidentical-part controls in that experiment. Without an eligible user geometry or a specific accuracy discrepancy to resolve, this is a reasonable stopping point. [Inventory](repeats/STOCK_INVENTORY.md) · [Plain-text handoff](HANDOFF_TO_CLAUDE.txt)

All new measurements used a Linux container with a 16 GiB cgroup budget and four CPU equivalents. The reported repeated-array costs used one numerical thread. Synthetic cases covered 180 angles over 360°, and the airfoil covered the release's 180-angle semicircle. Native Linux calculations loaded the distributed compiled libraries. Windows, a physical 32 GB desktop, and the frequency of eligible geometry in customers' files remain untested. The archive includes raw complex fields, worker receipts, costs of rejected attempts, and independent rescoring code. [Reproduction details](REPRODUCE.md) · [Archive digest](ARCHIVE.json)
