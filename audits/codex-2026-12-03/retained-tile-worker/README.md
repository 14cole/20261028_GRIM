# Compressed frequency worker reaches its retained-tile limit

The witness asks the GHOST desktop planner to price 3.0 and 3.06 GHz on a four-CPU allocation with a 9 GiB solve budget. It executes the 3.0 GHz worker alone with the two CPUs and RAM that the two-worker plan assigns it. The ring has 5,184 fixed P1 panels and 10,368 unknowns. Each polarization has 180 monostatic angles. At the original commit, VV finishes and the other polarization reaches its retained-tile limit during assembly.

## Recorded result

The public harness reproduced the refusal after 372.8 seconds with the original 3.443264365 GiB worker grant. After all VV angles completed, tile (45, 93) would have raised stored payload to 1,254,637,072 bytes against 1,254,602,112 bytes allowed. The earlier replay first exceeded its allowance at tile (13, 93). Both runs reached the same storage check with identical product revision, mesh and grant; the measurements do not establish the cause of the difference in their internal allowances. [Recorded output](observed.json)

## Run

Use the repository's numerical Python environment on Linux with four available physical cores and at least 9 GiB of usable solve capacity. The measured Linux x86-64 host had a four-CPU cgroup quota and 16 GiB of RAM. It ran Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and psutil 7.2.2. From the root of a clone of 14cole/20261028_GRIM, fetch the audit branch and both pinned source commits if needed.

```bash
git fetch origin codex/ghost-compressed-retained-tile-witness-2026-12-03
git switch --detach FETCH_HEAD
git fetch origin 6d6ad0ddf33d416d808e7c9b3e58319e139fe9bc 969d6aff8ecb84ecd3b9b616faf88ab5a4f75860
python audits/codex-2026-12-03/retained-tile-worker/witness.py
```

The script exports the pinned solver and bundled libraries to a temporary directory. It reads 480_ring.geo from the public Q4 fixture at 969d6af, changes the eight subdivision counts from 5 to 54, and sets relative permeability to 1.4 − 0.08i. It checks the resulting geometry's SHA-256 before invoking the solver. Output is scalar JSON. Pass `--product <commit>` to test a proposed revision fetched into the same clone.

| JSON outcome | Interpretation |
|---|---|
| `retained_tile_refusal` | VV completed. The Compressed tile store raised the recognized MemoryError on the 10,368-unknown system. The output records the first rejected tile, byte counts and whether they match the original figures. |
| `published` | The worker returned a Compressed field at 3.0 GHz. The harness verified the system quality gate, worker grant, mesh and all 180 finite complex samples in each polarization. |
| `pool_not_admitted` | The planner omitted a requested worker or the two reservations exceeded the available budget. The output lists the plans. |
| `unexpected_error` | Setup failed or execution produced a different exception or invalid result. The command exits with status 1 and prints a traceback to stderr. |

A successful replay of the original failure exits with status 0. Use the JSON outcome to distinguish reproduction from a successful worker solve. The excess at the first rejected tile does not determine the extra RAM needed to finish the operator. The original sweep redid both frequencies in the parent and agreed with serial Dense to 1.28e-14 of peak across both polarizations. Only the isolated 3.0 GHz refusal was independently identified. [Original report and evidence](https://github.com/14cole/20261028_GRIM/blob/443d391/audits/codex-2026-12-02/routing-response/REPORT.md#L77-L81)
