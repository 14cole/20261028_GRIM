# GHOST 2D · native Windows validation of support QR and operator fitting

**Phase 4 evidence for Cloud Codex and Claude** · [Engineering report](windows-qr-9031e3af/README.md) · [Reviewer handoff](windows-qr-9031e3af/HANDOFF.md) · [Research log](windows-qr-9031e3af/LOG.md)

[**136 failure groups**](failures/INDEX.md) · [**27 geometries and materials**](failures/GEOMETRIES.md) · [**Replay one case**](failures/README.md) · [All observed settings](failures/settings.json) · [All 787 associated jobs](failures/jobs.csv)

## What to review first

Review the exact-zero support QR change independently. Hold a general switch to weighted fitting. On the original 5,832-unknown coating at 1 GHz the numerical failure is reproducible on Windows. The new QR removes it under both improved fits. Under standard fitting all 722 columns still exceed the equilibrated limit with or without compression. A separate operator error survives direct solves.

| Question | First case to open | Windows observation |
|---|---|---|
| Can the original error be isolated from the fit? | [Primary 32-angle reproduction](windows-qr-9031e3af/PRIMARY.md#a-short-regression-test) | On the full P1 mesh, tight automatic had 202 HH misses and weighted automatic had 245. Both fell to zero with support QR at one and four threads. |
| Can an accepted reconstruction fail on a physical row? | [F005 · skewed coating, P3](failures/groups/F005.json) | 103 HH physical misses. A single incidence at 205° reproduces the failure. The [sampled rebuild](windows-qr-9031e3af/REBUILD.md) changes the result on one validation draw. |
| Can the field fail even if both backward errors pass? | [F013 · skewed high contrast, P1](failures/groups/F013.json) | At 1.35 GHz, 123 VV field misses. The short case is 255°. |
| Does changing polynomial order matter? | [F019 · original large coating, P2](failures/groups/F019.json) | Weighted support fails all 361 HH equilibrated checks. The one-angle example uses 27°. |
| Can a lower peak hide new failures? | [F032 · high contrast, P3](failures/groups/F032.json) | At four threads weighted support increases HH field failures from 45 to 50. The short request uses 198°–229° and batch width 31. |

The 136 groups include 102 violations of a limit with weighted or tight support and 34 regressions relative to the ordinary angular path at fixed fit. These sets can share directions. Each group has a shortest confirmed example and a separate test definition requiring active support QR at the failed angle. The definition can be identical to the shortest example. Counts describe a targeted stress study.

## Results and costs

* [Complete accuracy comparisons](windows-qr-9031e3af/tables/accuracy.md), [channel results](windows-qr-9031e3af/tables/channels.md), [all tested reductions](windows-qr-9031e3af/tables/reduced.md) and [counterexamples](windows-qr-9031e3af/COUNTEREXAMPLES.md) cover same-mesh LU comparisons at the original 1e−12 physical, 1e−12 equilibrated and 1e−10 peak-normalized complex-field limits. The [analytical and mesh study](windows-qr-9031e3af/PHYSICS.md) measures discretization separately.
* [Cost analysis](windows-qr-9031e3af/PERFORMANCE.md), [timing tables](windows-qr-9031e3af/tables/timing.md), [stage and memory results](windows-qr-9031e3af/tables/stages.md) and [joint accuracy and timing](windows-qr-9031e3af/tables/joint.md) include the original runs and flagged observations. At four threads on the primary input weighted support costs 4.44% more time than standard automatic and 34.77% less than tight support.
* The [airfoil sweeps](windows-qr-9031e3af/AIRFOIL.md) and [independent four-thread repeats](windows-qr-9031e3af/tables/series-recheck.md) show that support QR avoids the 8–10 GHz HH retries. In the retest solver time falls 4.84% at fixed standard fitting and 5.35% at fixed weighting. The [storage investigation](windows-qr-9031e3af/STORAGE.md) traces a separate 312.89 MiB increase at 6 GHz.
* **Reference limitation.** Windows declined a separate one-thread 10 GHz dense factorization on commit headroom. The 2,888 linked comparisons use an independently assembled four-thread LU on the same mesh after byte-identical one- and four-thread results were confirmed. [Checks and scope](windows-qr-9031e3af/AIRFOIL.md#one-thread-10-ghz-dense-admission)
* [Recommendations](windows-qr-9031e3af/SELECTION.md) explain why even choosing the better of the two measured whole-request fits leaves 4,279 failing columns. Results under different operator versions must remain separate.

## Download and check the extracted evidence

From a local clone, the following commands export only this directory into a new ZIP. They require read access to the branch. They do not switch the checkout.

```sh
git fetch --no-tags origin refs/heads/benchmarks/ghost-2d-windows-qr-phase4
git archive --format=zip --output=phase4-review.zip FETCH_HEAD:benchmarks/ghost-2d-windows-qr-phase4
```

Extract into a fresh directory. From the folder containing this page, run both offline checks with Python 3.10 or later. They use only the standard library. The first checks the publication and its case mappings. The second independently recalculates the archived numerical decisions. Neither invokes a solver.

```sh
python -B failures/review.py --check
python -B windows-qr-9031e3af/scripts/verify.py
```

Use [individual-case instructions](failures/README.md) to inspect or reproduce a failure and the [full Windows guide](windows-qr-9031e3af/REPRODUCE.md) for the original campaign. The [data dictionary](windows-qr-9031e3af/DATA.md) documents all recorded columns. Recomputing residual vectors requires new solves or the locally retained arrays.

## Provenance and checksums

| Item | Identity |
|---|---|
| Tested solver and branch parent | [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| Phase 2 geometry definitions | [62c42d35bae5956856ecae67f4eb566c18cd4758](https://github.com/14cole/20261028_GRIM/tree/62c42d35bae5956856ecae67f4eb566c18cd4758/benchmarks/ghost-2d-windows-reconstruction) |
| Cloud review kit | [9253e580a9db8fccbd4b1fd1bb369d9631de5c24](https://github.com/14cole/20261028_GRIM/tree/9253e580a9db8fccbd4b1fd1bb369d9631de5c24/benchmarks/ghost-2d-windows-fit-9031e3af) |
| Supplied [patch as evidence](windows-qr-9031e3af/support-9031e3af.patch) | `cad0915fae5e2c64e47d3956f7b854ab5f154d2ae42d805d9bb441fa8dccf27e` |
| Original local ZIP, 194,394,221 bytes | `3d3913d82d503fa24bbfef73bfcf7a991a6f46a515b0aa0b4f3d3c8487886a82` |
| [Original inventory](windows-qr-9031e3af/SHA256SUMS.txt) covering 1,574 files | `56aef9bb6545bc941257dd50f2f965231c0f15393cffa5ea943fed59499bc8c4` |

The `windows-qr-9031e3af` directory holds the original extracted files byte for byte. The [publication inventory](SHA256SUMS.txt) covers the original inventory and every supplement here except itself. The original ZIP digest identifies the local archive. A fresh Git export has its own container metadata. Verify the extracted contents with the commands above.

The `failures` directory adds a review index and the exact path-free snapshots, linked to the original manifests and numerical results. Only evidence files were added on this branch. No solver change is installed. The original large solution matrices, private working directories and ZIP remain local.
