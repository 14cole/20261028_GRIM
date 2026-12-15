# GHOST 2D engineering knowledge base

Start here to investigate solver accuracy, runtime or RAM use. This guide covers the 2D CPU solver through [`1e208f4`](https://github.com/14cole/20261028_GRIM/tree/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5), the merge of [#60](https://github.com/14cole/20261028_GRIM/pull/60). It records the evidence behind the decisions. For current behavior, check the [numerical methods](../../tools/GHOST/NUMERICAL_METHODS.md), [run profiles](../../tools/GHOST/RUN_PROFILES.md) and the revision you are running.

## Find the right evidence

| Question | Where to look |
| --- | --- |
| Which changes reached the solver, and why? | [Research history](RESEARCH_HISTORY.md) |
| How do I reproduce the 1–10 GHz airfoil sweep or audit an asymmetric geometry? | [Benchmarks and protocols](BENCHMARKS.md) |
| Which experiments backfired, and what would justify revisiting them? | [Rejected approaches and tradeoffs](REJECTED_APPROACHES.md) |
| What did independent reviewers test at each revision? | [Review history and original reports](REVIEW_HISTORY.md) |
| What remains open, and how would we decide? | [Research roadmap](ROADMAP.md) |
| How should a new result be recorded? | [Documentation conventions and result template](AGENTS.md) |

## Read this before comparing runs

- **Identify the actual backend.** Automatic can select dense LU or compressed assembly. Compressed can use a hierarchical matrix, tiles, or different paths for the two polarizations. Capture the selection, warnings and failed attempts. A faster solve may have avoided a fallback.
- **Separate three accuracy questions.** A small residual measures a solve against a matrix. A same-mesh dense comparison measures the effects of compression and the linear solve. Independent series, volume methods and mesh studies test the physics and discretization. A solver can pass the first two and still miss an important junction field.
- **Compare like with like.** Use the same geometry file, units, material tables, mesh, angles, thread budget and machine. Time fresh processes in alternating order. Measure audits separately from timed solves. A process peak includes workspaces that the retained matrix byte count omits.
- **Use general geometries.** Keep the airfoil as a repeatable workload. Include asymmetric conductors, dielectric interfaces, close gaps, stacks and impedance cards before generalizing a gain. Avoid attributing a symmetry shortcut to arbitrary geometries.

## Defaults at the snapshot

| Setting | Default | What a controlled comparison changes |
| --- | --- | --- |
| `GHOST_HMATRIX_EXPERIMENT` | `standard` | `contact` changes partitioning and can tighten the initial fit. `weighted` emphasizes weak rows and columns. `both` combines ordering and weighting but omits the stricter standalone weighted sampling policy. |
| `GHOST_HMATRIX_SHEET_PAIR` | `separate` | `memory` and `disk` share compatible mixed sheet and dielectric queries between polarizations. Each still needs its own factorization. |
| `GHOST_HMATRIX_COATING_ACCURACY` | `standard` | `tight` requests a 1e-13 initial fit for eligible coated systems. |
| `GHOST_HMATRIX_PROJECTION_CHECK` | `0` | `1` checks far-list recompression against the computed fit. Hierarchical integrity scans run in either mode. |

The default hierarchical entry threshold and the relaxed-separation cap both happen to be **1,024 unknowns**. One concerns the entire system. The other limits the size of each cluster in an extra admissible pair. See [compression decisions](RESEARCH_HISTORY.md#compression-and-factorization).

## Diagnose a surprising result

| Symptom | First comparison |
| --- | --- |
| A rotated model solves but the axis-aligned one hits a rank cap | Check coincident-point ties separately from an extended gap across a cut. Compare inverse ranks with [the stack and bridge controls](REJECTED_APPROACHES.md#ordering-and-fit-accuracy). |
| A certified run stops at a card while a specified run exports | Read the frequency, contact kind and measured distance in `sheet_dielectric_junctions`. Follow [the TE contact and gap checks](RESEARCH_HISTORY.md#welded-contacts-and-finite-gaps). |
| The sampled gate passes but dense fields disagree | Check support, winding, units and material assignment first. Then compare full residuals, per-channel complex fields and conditioning on [the identical mesh](BENCHMARKS.md#accuracy-checks). |
| A solver upgrade changes peak RAM unexpectedly | Compare actual backends, failed attempts, operator and inverse storage, scratch, assembly workers and peak sampling scope. See [joint assembly](BENCHMARKS.md#paired-compressed-assembly). |
| A checksum or projection fails | Identify the failing stage and whether the request was replayed. Verify the fresh solve independently. See [integrity coverage](RESEARCH_HISTORY.md#integrity-and-acceptance). |

## Status boundary

PRs [#47](https://github.com/14cole/20261028_GRIM/pull/47) through [#60](https://github.com/14cole/20261028_GRIM/pull/60) had merged at this snapshot. Three independent **drafts** shared the same parent.

| Proposal | Snapshot head | Scope |
| --- | --- | --- |
| [#61](https://github.com/14cole/20261028_GRIM/pull/61) | `5c1a5f08` | Opt-in direct flux on eligible separated P1 dielectric supports |
| [#62](https://github.com/14cole/20261028_GRIM/pull/62) | `b7e6c473` | Integrity of retained tiles and reporting of replay failures |
| [#63](https://github.com/14cole/20261028_GRIM/pull/63) | `cbc136f0` | Assembly geometry reuse and reduced forward-product copying |

The [independent review](REVIEW_HISTORY.md#direct-flux-and-tile-integrity) approved #62 and identified two conditions for #61. Check the linked PRs for later changes. The [airfoil comparison](BENCHMARKS.md#stock-airfoil-sweep) isolates #63. It gives no estimate of the cumulative gain since the beginning of the optimization work.
