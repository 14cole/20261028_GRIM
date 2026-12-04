# Native Windows first-matrix admission study

Each revision ran once through the public certified Automatic fresh-run entry on the tilted 382 GHz strip with a 5.25 GiB grant, 180 monostatic angles and both polarizations. Each used a separate Windows Server 2025 x64 VM with the packaged kernels. The observer recorded inputs, outcomes and the ledger’s own readings at each new matrix admission. An external process sampled the solver process tree at 50 ms intervals. The earlier funded Windows Dense run and the earlier unguarded certified recovery at the same grant supply the saved field references.

| Revision | Outcome | Matrix admissions passed / checked | Wall seconds | Peak working set, GiB | Peak private commit, GiB |
|---|---|---:|---:|---:|---:|
| dd04f00, whole process | certified | 2 / 2 | 774.2 | 3.714 | 3.967 |
| 92096b3, request-owned | certified | 2 / 2 | 785.0 | 3.711 | 3.967 |
| 1f64447, PR 31 | certified | 2 / 2 | 779.7 | 3.715 | 3.988 |

## Release candidate

The release published 4,852 cubic panels, 14,556 unknowns. The coordinate/connectivity/primitive fingerprint matched both references. Maximum field differences normalized by each polarization's reference peak were TE 6.89e-16, TM 1.94e-15 vs the previous PR 31 implementation and TE 6.89e-16, TM 1.63e-15 vs the funded Dense run. The condition estimate was 10227 and the maximum residual was 1.85e-15.

### Whole admission trace

| Degree | New matrix payload, GiB | Process working set, GiB | Process private commit, GiB | Charge after allocation, GiB | Result |
|---|---:|---:|---:|---:|---|
| P2 | 1.403 | 0.184 | 0.474 | 1.877 | admitted |
| P3 | 3.157 | 0.259 | 0.485 | 3.643 | admitted |

### Owned admission trace

| Degree | New matrix payload, GiB | Process working set, GiB | Process private commit, GiB | Charge after allocation, GiB | Result |
|---|---:|---:|---:|---:|---|
| P2 | 1.403 | 0.183 | 0.472 | 1.873 | admitted |
| P3 | 3.157 | 0.261 | 0.488 | 3.627 | admitted |

### Release admission trace

| Degree | New matrix payload, GiB | Process working set, GiB | Process private commit, GiB | Charge after allocation, GiB | Result |
|---|---:|---:|---:|---:|---|
| P2 | 1.403 | 0.183 | 0.472 | 1.873 | admitted |
| P3 | 3.157 | 0.261 | 0.487 | 3.627 | admitted |

The full release suite passed all 109 tests on Windows, including GUI coverage. The final Actions run is https://github.com/14cole/20261028_GRIM/actions/runs/47405457917. The earlier two computations tested research revisions and have separate raw records. These data cover one Windows geometry, grant and run per revision. Do not infer a performance gain or a memory ceiling across machines from these measurements.

Extract VALIDATION.zip, then run the following commands in the extracted directory.

```sh
python unpack_verified.py
for spec in whole:first-matrix owned:owned-first-matrix release:release-first-matrix; do
  name=${spec%:*}
  label=${spec#*:}
  python score.py "raw/dense-reprice-${label}-strip525" raw/dense-reprice-public-entry-strip525 raw/dense-reprice-stock-funded-strip "replayed-${name}.json"
  cmp "replayed-${name}.json" "score-${name}.json"
done
```
