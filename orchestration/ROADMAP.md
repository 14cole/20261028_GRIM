# Program roadmap

**22 December** · [RC1 release dashboard](RELEASE.md). Finish independent review and native Windows validation before considering adoption. Defer estimator changes, worker scheduling and further tuning. Entries below describe the research history and backlog.


[Dashboard](../README.md) · [Ledger rules](PROTOCOL.md) · [Scorecard](validation/SCORECARD.md)

A priority reserves attention, never a running computer. The machine-readable assignments are the only offers. Active work has right of way. The research backlog below has no scheduled jobs.

## General backend program · 21 December

[Current handoffs](CYCLE.md) · [Coverage and decision rules](validation/BREADTH.md) · [Panel and reproduction](tools/portfolio/README.md)

The primary measure is time to a complete, validated result across unrelated geometries and materials. Also track worst-case RAM and numerical stability. Aim for 20–30% less family-median application time over a development cycle. No forecast of that gain has been made. Preserve prior numerical and budget decisions, independent review and owner sign-off.

| Planning share | Priority | Next decision |
|---:|---|---|
| 30% | Native and shared assembly | [0039](assignments/G2D-0039-v001.json) isolates the existing P1 candidate across eight families. Profile remaining common costs at dense and compressed scale before a new kernel. Check unchanged paths and native library fallbacks. |
| 25% | Parallel frequency throughput | [0040](assignments/G2D-0040-v001.json) separates team size, admission, reassembly, startup and tail effects. Reuse the existing scheduling evidence. Windows [0006](assignments/G2D-0006-v001.json) stays behind [0019](assignments/G2D-0019-v001.json). |
| 20% | Compression and factorization | Measure assembly, rank and live workspace from the transition through 15k–30k systems. Seek broadly cheaper construction and solves. Reward savings at equal delivered accuracy, including refusal and recovery. |
| 15% | Automatic discretization | Compare fixed physical convergence targets at equal total cost on several geometry classes, literal polygons and explicit smooth data. Require both channels. Preserve unsupported-path behavior. |
| 10% | Specialized accuracy research | Finish [0038](assignments/G2D-0038-v001.json) review and keep the high-contrast, loss, resonance and contact exceptions as regression challenges. No new narrow study unless it exposes a common bottleneck or correctness risk. |

These are planning shares for new effort. They do not assign CPU time, preempt existing work or throttle urgent correctness and integrity investigations. Prioritize experiments by measured end-to-end opportunity. Track total customer time separately from per-stage changes. An improvement on a single example stays scoped to it.

**Order of work.** Cloud owns the panel and cost attribution, then tests scheduling and scale. Claude finishes current reviews before taking the next independent offer. Persistent keeps its current run and order. The [cycle brief](CYCLE.md) records the handoffs. No release or integration is scheduled.

### Current result and transfer checks

[0039 evidence](https://github.com/14cole/20261028_GRIM/blob/60e7d7f4c367bcf67355b1f89a28b2b7e5d5f167/README.md) · Native assembly cut median family solver time by 11.4% with or without the airfoil, across 16 small Linux cases. The assembly median fell 23.7%. Peak RSS was flat. This satisfies the initial screening scope only. Independent review is pending. [0041](assignments/G2D-0041-v001.json) covers transfer at scale. The conditional Windows offer [0042](assignments/G2D-0042-v001.json) follows existing assignments and a favorable scale review. No launch is implied.

### Alternative solver architectures

**NVIDIA acceleration requires zero additional installation on the user's machine.** Keep CPU execution self-contained. No package, toolkit, driver, runtime or service installation, including automated setup. Skip GPU research on an incompatible host. [Deployment constraints and historical benchmarks](knowledge-base/ARCHITECTURES.md) apply to future offers.

Keep fundamentally different methods in scope. Favor approaches that reuse the expensive work over a full monostatic sweep. After [0041](assignments/G2D-0041-v001.json), use the measured cost distribution to decide whether to prototype shared nested bases with a reusable factorization. Revisit the fast multipole method for a demonstrated capacity gap or a new way to reduce repeated solve work. Preserve the current queue. These are research directions, with no new assignment, backend choice or desktop action.

## Prior research backlog

Use the following as reference and stress coverage. Check the ledger for submitted and closed work before assigning anything. The former review sequence is [archived](https://github.com/14cole/20261028_GRIM/blob/af6b56005e870c48fb775c5f629a530c4cc7d6e9/orchestration/ROADMAP.md).

### Correctness and resources

- Compare adjoint contributions across the six 2,208-panel controls and check the scaled condition estimator around the limit. Require separate conclusions on compression error, condition estimation and physical convergence. Test forecast alternatives against completed sweeps as well as early refusals.

- [G2D-0007](evidence/records/cloud/G2D-0007-v001-investigation.md) repeated the control and challenged asymmetric TYPE 5 interfaces. Check [the 43 HH misses and the fivefold query growth](evidence/records/cloud/G2D-0010-v001-controls.md) before any promotion. Check the high-contrast elliptical condition estimate against refined meshes and nearby frequencies. Independently verify closed-loop eligibility and the true physical error of the lower-contrast ellipse. Use multiple seeds, coarse and fine P1, sharp and non-circular interfaces, weak attenuation, near contact and material changes. Verify P2/P3 stay on supported formulas. Confirm worst errors, analytical convergence and rank tails before any implementation proposal.
- Separate support QR, retained-system correction and weak-row approximation. First review the exact implementation, then reproduce nested 100/200/400, the 5,832-unknown coatLarge 256+105 split and support changes on both compressed paths. Tiled conservative sampling has false refusals. Keep physical checks, all-row audits, conditioning and integrity. Do not route automatically using a sample alone.
- Map peak memory by stage, private commit, process tree, retained storage and inverse workspace. Include rotated narrow gaps, stacked slabs, large coatings and near-contact cross-cut counts. Test a conservative rank floor and holdout geometries. Never discount forecasts solely because median observed RSS is smaller.

### Physical accuracy and generalization

- Study 0.00001 dB and 0.00001° under the existing checks. Use the [dynamic range protocol](validation/SCORECARD.md), analytic zeros and deep bistatic nulls on asymmetric bodies, polarization changes, loss, near resonances, and mesh convergence. Compare direct and reconstructed batches. Assess the forecast cost of satisfying angular phase near zero. Do not lower production criteria.
- Investigate independent face selection on each coated core, loss floor, complementary uniqueness, partial and IBC-backed coatings, nested dielectric shells, and two-face behavior on weak loss. Keep the standard representation while counterexamples remain.
- Revisit contact mesh refinement near high-permittivity gaps, multiple cards, tapered impedance and dispersive junctions. Compare independent FEM and extrapolation over grading floors. Never issue a convergence certificate from a saturated junction.

### Longer horizon

Explore nested-basis construction or proxy surfaces above 30k, condition estimation cost, and tile-integrity overhead only after a measured bottleneck. Prefer replacing a slower method with one proven internal choice. Retire test switches once a default and rollback window are approved. No symmetry-specific development or accuracy menu.
