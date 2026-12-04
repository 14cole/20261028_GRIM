# Quality-refusal controls for the certified Dense recovery

Both complete Linux jobs on product 5726e79 stopped at the same quality or resource gates as stock main 5d39208. The per-mesh Dense recovery planner was called zero times. No fields were published.

| Control | Final exception | Condition estimates in the error, stock and product | Wall s | Peak process RSS GiB |
|---|---|---|---:|---:|
| Nested two-material pentagon, 18 GHz, 13 GiB | ValueError | 3.54471e+06, 2.80528e+06, 2.97248e+06 | 53.9 | 1.269 |
| Coated pentagon, 120 GHz, 4 GiB | MemoryError | 3.08672e+08, 3.37191e+08 | 223.7 | 2.008 |

The nested job reported the final reference-mesh condition and the two earlier adaptive refusals. On the coated job the two adaptive condition estimates exceeded 1e6 and the reference mesh subsequently exceeded the RAM allowance. The product progress callback, exception history and call counter all agreed. The recorded native libraries were libghost_far.so, libghost_table.so.

The two jobs ran in fresh interpreters on separate Ubuntu 24.04 GitHub Actions VMs with 4 logical CPUs and 15 GiB RAM. RSS is the Linux per-process high-water reading. The branch contains the archived Claude driver and the literal geometry and stock records verified against commit 7e986f4. The product backend directory hash is 6d7597d7378d4195f544766858cac39010ba8747.

The separate synthetic run_fresh boundary replay used 2 GiB. Its per-mesh decisions inherited 1.999999881 GiB on frequency one and 1.998045025 GiB on frequency two. An external 1.5 GiB booking retained the Compressed refusal. The worker replay with a 2 GiB booking attempted zero repricings, both with and without a preselected backend. These two routing tests use injected numerical failures.

## Reproduce

    python audits/codex-2026-12-04/dense-reprice-controls/check_control.py nested18_13
    python audits/codex-2026-12-04/dense-reprice-controls/check_control.py coated120_4

Run from a checkout of this branch. For the dependency versions, runner settings and committed criteria, see the workflow and PLAN.md. Raw exception diagnostics, host records, per-process measurements and verified artifact digests are under results/. [Actions run 47400034487](https://github.com/14cole/20261028_GRIM/actions/runs/47400034487)
