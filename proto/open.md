# Second review, open stage

Use the setup in [reproduce.md](reproduce.md) with the same unmodified source archive, working from the review root. Copy this branch’s ref, cases and proto directories alongside src. Use a new out directory to avoid overwrite questions. Do not start the full GRIM window.

For the supplementary cases and the four first-use exercises, run the following commands. The two T2 columns labeled reference in [the page results](../cases/t2_page_results.csv) enclose the maximum. The witness column contains a separate direct solve at a known in-box point. Frequencies are discrete. The 32 Off Angle cases change the permittivities to preserve a common quarter-wave condition at the tested angle. The fixed 50/50 blends use two constituent values scaled to 90% and 110% of the certified S0–S5 samples.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export XDG_CACHE_HOME="$PWD/home" MPLCONFIGDIR="$PWD/home/mpl"
refenv/bin/python ref/open.py
refenv/bin/python ref/pole.py
refenv/bin/python ref/damaged.py
refenv/bin/python ref/t2_angle.py
refenv/bin/python ref/t6_separate.py
venv/bin/python proto/open_review.py
venv/bin/python proto/open_repeat.py
venv/bin/python proto/damaged.py
venv/bin/python proto/t2_angle.py
venv/bin/python proto/t6_separate.py
refenv/bin/python proto/p4_binary.py
venv/bin/python proto/t12_ui.py
venv/bin/python proto/t12_fault.py
python3 proto/view.py
```

The map generator reads [the full one-degree data](../cases/t1_angles_full.csv.gz) and creates out/coated_sections.html. To regenerate that CSV from the raw body runs, follow reproduce.md and run the following two steps last. The earlier commands without --all preserve the smaller blind-stage table.

```sh
venv/bin/python proto/t1map.py --all
venv/bin/python proto/t1publish.py --all
```

The separated-sphere check uses the same 0.33 in thickness and property contrasts as the blind-stage deep minimum. Two independent periodic boxes each hold 36 randomly placed spheres. Analytic gaps exceed the voxel diagonal at both mesh sizes. The two phase coefficients in each field have equal complex argument. The real finite-volume problem therefore scales to the complex solution. This is a quasistatic cell limit and uses the trace average, with the represented volume fraction recomputed at each resolution. No experimental data enter.

T12 uses visible controls at 1550 by 1000 in offscreen Qt on Linux. Indices are platform dependent. The reference job descriptions and ingredient CSVs are committed. The fault control loads a copy of the CSV writer using the wrong power of ten, leaving the solver and the archived source alone.

For the earlier branch use [first.md](first.md). After preparing the scratch directory in step 5, run `venv/bin/python proto/first_focused.py` for the two GUI mutations on their individual regressions. They are quicker than the legacy complete suite. Use [the mutation plan](../cases/t11_plan.md) and [its extension](../cases/t11extra_plan.md) to replay T11. Both operate on a separate source copy. Selected tests and independent response probes give a lower bound on the harmful mutations, since a missed change could affect other inputs.

## P2 and the joint tolerance test

```sh
refenv/bin/python ref/t2_joint.py
refenv/bin/python ref/t2_joint_check.py
refenv/bin/python proto/p2_joint.py cases/t2_joint.json cases/t2_loss.json cases/t2.json
refenv/bin/python proto/p2_joint.py cases/t2.json --cap 12000
venv/bin/python proto/t2_joint.py
```

These examples are arrays of PEC stacks at normal incidence. A layer row is [inches, real εr, real μr, common loss tangent]. The two constitutive values are ε = ε′(1−j tan δ), μ = μ′(1−j tan δ). R is null or a positive shunt sheet in Ω/sq on the front. The scales apply to all layers, with fractional half-widths [thickness, ε, μ]. Frequencies are a discrete list in GHz. Do not use this input format for other geometries. The driver uses the short-circuit check where applicable, then either standing fields or a travelling wave recursion with interval subdivision. A numerical lower witness alone cannot justify a pass.

Let t, a, b be positive shared multipliers on thickness, ε and μ. Phase thicknesses all scale by u = t√(ab). Wave admittances all scale by h = √(a/b). At fixed u, if Y is the normalized admittance of the stack before adding the surface sheet at h = 1, its total normalized admittance becomes c + hY with c the normalized sheet conductance. The sign of the derivative of absorbed power with respect to h is the sign of

    Re(Y) (1−c²) − 2 c h |Y|² − Re(Y) h² |Y|².

For a passive stack this decreases or is constant. Absorption has its minimum at an endpoint of the feasible h interval. For fixed u and h require t to lie in the intersection of its entered interval with [u h / a_max, u h / a_min] and [u / (h b_max), u / (h b_min)]. Pairwise overlap gives the two endpoints used in ref/t2_joint.py. Now branch over u only. The solver tests both h endpoints for every u subinterval with interval arithmetic and stops when the maximum upper bound and a feasible lower bound are close enough. At singular transfer ratios use the passive upper bound until the box is subdivided. The examples use SI c, with free-space impedance enclosed by [376.73031,376.73032] Ω. This calculation does not cover interior sheets, distinct per-layer perturbations, a continuous frequency band, or oblique waves.

### Two fresh application runs

| Test | Certified maximum dB | Highest point found by Verify, Impedance and peak search, dB | Direct solve at witness, dB |
|---|---|---:|---:|
| joint | −3.948277 to −3.945190 | −16.947426 | −3.948240 |
| damped | −3.055173 to −3.051337 | −3.055062 | −3.055062 |
| near_match | −24.396631 to −24.394253 | −24.396584 | −24.396584 |

The joint case gives a stable false pass on all three Verify levels at −10 dB. The [witness](../cases/t2_joint_check.json) is an ordinary perturbed stack. The three 80-decimal travelling-wave checks and direct solver results differ by less than 4×10⁻⁹ dB. Finer brackets used 97, 193 and 31 boxes, respectively. Each bound is for the mathematical model with the specified constants, distinct from machine arithmetic in FREDDY.

The 0.04 dB prototype resolved 17 of 18 supported shared-scale examples at the default work limit. S3 took 4,949 intervals and 9.72 CPU seconds when the limit was raised. L0–L3 are independent tolerances and correctly return unresolved. The original near_match check using standing fields alone reached 3,000 intervals with no decision. The travelling-wave version needed 19 at the default accuracy. Test and retain both formulations. Nothing here promises an interval enclosure for inputs outside the class described above.
