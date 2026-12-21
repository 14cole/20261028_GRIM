# G2D-0030 · Dense recovery on Windows

[Windows observation](https://github.com/14cole/20261028_GRIM/blob/c2187d4f98d984637398f47eedca12d18ac4fcfb/orchestration/evidence/records/windows/G2D-0019-v001-rejection.md) · [Model and controls](observations/account.json) · [Harness](scripts/account.py) · [Provenance probe](scripts/ownership.py)

**Keep every memory limit.** The reported refusal is consistent with a live private-commit allowance that excludes the already allocated dense matrix. Actual private growth attributable to the live matrix was not recorded. A false refusal on that machine is plausible and unproved. No Windows execution here.

## Trace

In the [pinned main ledger](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/memory_budget.py), total live capacity is the minimum of stable reservation, explicit and scheduler caps, and current physical and commit ceilings. An RSS hint can raise physical credit. Private credit requires registered numeric payload plus matching measured private growth, or the priced process baseline. [Dense spool admission](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/dense_memory.py) subtracts resident bytes from this minimum. A dense allocation can therefore reduce the OS free commit and also be subtracted from the resulting live ceiling without the offset that a registered payload receives.

At 22,794 unknowns one complex128 square matrix is 8,313,062,976 bytes (7.742 GiB). Windows reported zero registered numeric bytes, 0.125 GiB credited commit, 7.9590 GiB resident, 8.3923 GiB free commit, a 12 GiB cap and zero retained workers. The 256-column workspace is 64 MiB + 192 × 22,794 × 256 + 32 × 22,794 × 64 = **1,234,161,664 bytes**. Net headroom reported was **−1,182,799,053 bytes**.

The Linux replay uses the actual ledger and admission functions with model telemetry. It derives the initial reserve from the reported shortfall, RSS and free commit, so agreement to the byte is an accounting reconstruction. The workspace calculation is independent. The matrix descriptor carries the size only. No 8 GiB allocation is needed. In this model a full batch needs **2,416,960,717 bytes** of additional proven credit. The planner can narrow to one column with 1,300,966,477 bytes of credit.

| Scenario | Workspace available, bytes | Admitted columns |
|---|---:|---:|
| As reported | −1,182,799,053 | 0 |
| 1 GiB eligible private growth | −109,057,229 | 0 |
| 2 GiB eligible private growth | 964,684,595 | 194 |
| One byte short of full | 1,234,161,663 | 255 |
| Full boundary | 1,234,161,664 | 256 |
| Matrix-sized verified growth assumed | 4,338,990,711 | 256 |

The maximum increase is limited by other caps. In a deterministic 600-point grid varying RAM, scheduler reservation, commit and private growth, 81 widths increased, 474 still refused and none decreased. This grid is deliberately constructed. These counts are not estimates of Windows recovery rates. Sixteen controls preserved the original widths, including missing probes, overlap, already-priced payload, pending allocations, workers and pre-existing growth. Some negative headrooms move closer to zero under a different binding limit with the same refusal. Seven boundary scenarios include one byte short of a single column.

## Ownership and safety

Track the exact newly allocated regional array and request by weak identity, including pointer, shape, dtype, owning writable Fortran storage and private memory before allocation. Credit at most its bytes and measured private growth since both request entry and pre-allocation. Require an unshared request, known telemetry, no other numeric or worker charge, no pending construction, and sufficient current commit above reserve. Only the commit term may increase. Limit the increment by every other ceiling and by current spare commit. Never enlarge the reservation. The harness shadows the decision on live solves and always uses the original result. Array identity alone cannot establish private attribution in the presence of unrelated private allocations.

The first probe consumed the token at the first disk LU. On a nested body (1,120 unknowns) and airfoil (2,996) it missed the reused buffer in both second polarizations. The second probe rearmed the token only after successful restoration of the exact buffer in the same request. Both polarizations were then recognized on both geometries. Eleven controlled observations include cancellation, copies, views, another destination and loss of exclusive ownership. On each geometry, memory LU, disk LU and the two disk observers matched exactly in hashes of all four solution batches and 128 fields. All eight solves passed. This was a correctness experiment on Linux temporary storage, with no Windows private-credit change and no disk-performance claim. See [disk observations](observations) and [token checks](observations/tokens.json). Closeout of a failed stream is separate from this LU buffer restore.

**Before implementation** capture private bytes at request entry, immediately before the fresh allocation, after assembly, before each spool and after restoration on Windows. Record the non-owning, overlapping, refused and cancelled cases, plus process-tree peak commit and actual spool workspace. Check that no other forecast or reload credits the same buffer. Limit any proposal to verified live ownership and repeat under pressure with unchanged gates. A denied or vanished probe must preserve the conservative decision. The Linux prototype uses serial in-memory hooks, excludes paired preallocation and cannot certify Windows behavior, worker races, other matrix families or real disk exhaustion.
