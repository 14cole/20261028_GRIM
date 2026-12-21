# G2D-0033 · Passive spool observer for a later native test

[Original Windows failure](https://github.com/14cole/20261028_GRIM/blob/c2187d4f98d984637398f47eedca12d18ac4fcfb/orchestration/evidence/records/windows/G2D-0019-v001-rejection.md) · [Linux accounting replay](https://github.com/14cole/20261028_GRIM/blob/bf8455f9c3c1191b3c95b93077433de415e40120/ACCOUNTING.md) · [Observer](scripts/spool_trace.py) · [Synthetic checks](scripts/observer_checks.py)

**No new Windows result or job.** Leave the current desktop queue and pinned jobs untouched. Use this only in a separately scheduled, manually reviewed diagnostic process. The observer never changes the admission return, requested width, memory forecast, worker grants, commit credit or scratch plan.

## Question

A reported dense disk attempt at 22,794 unknowns needed 1,234,161,664 bytes of workspace and had −1,182,799,053 bytes of net headroom. At least 2,416,960,717 bytes of additional admissible headroom would have been needed at full width. That was a historical observation. The required amount must be recomputed for the live attempt. Process growth alone cannot establish ownership or justify increased credit.

## Manual integration

Check out [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) separately. Inspect the observer, pin its checksum, and add the evidence scripts directory to the diagnostic harness import path. Use a fresh process and wrap exactly one existing serial solver invocation. The example assumes the invoking harness defines the pinned function, inputs and output directory.

```python
import json
from spool_trace import observe

events = []
try:
    with observe(events):
        result = solve(**inputs)
finally:
    try:
        with (output / "spool-observation.json").open("x", encoding="utf8") as f:
            json.dump(events, f, allow_nan=False, indent=2)
    except (OSError, TypeError, ValueError):
        print("Spool evidence incomplete")
```

The observer swaps four Python callables temporarily inside this one interpreter and restores them on exit, including on cancellation. No concurrent requests, background service, workflow or filesystem monitoring. It ignores foreign calling threads and declines nested observation. A spawned process would require separate instrumentation and is out of scope. Do not examine other sessions. Log compact data only. The Linux smoke driver imports procfs-oriented benchmarking code and is not the native entry point.

For a later agreed run, repeat the historical request with the original caps and settings, then compare with the observer disabled in a separate process. The target was the 8 GHz airfoil in inches, automatic, 361 azimuths, four threads, width 256, 12 GiB budget and validation draw 1108550776434041670. Verify mesh, revision, backend path and order against the linked Windows report. Use a previously approved reproducible seed harness if available. An ordinary clean solve that never reaches dense spooling supplies no evidence about the refusal. Do not bypass the memory check or induce resource exhaustion. Also run an asymmetric smaller dense disk control using both channels.

Inspect the measured live ceilings, binding constraint, requested workspace, net and shortfall, private bytes at request entry, before allocation, after assembly and at admission, worker status, width, restore and outcome. Confirm uninstrumented and instrumented solution hashes agree on successful pairs. Report refusals as outcomes, preserving the original exception. Store a sanitized summary and compact events with the native timing and host details on a fresh evidence branch.

A verified restore can make the same buffer eligible for observation again. A copy, destination allocation, lost owner, alias or failed restore cannot. Buffer identity uses weak references and checks shape, dtype, storage, ordering and address locally. No address leaves the process. `overlap_bytes` is at most the matrix size and at most the lower of post-assembly and admission private memory minus the larger of baseline and pre-allocation private memory, floored at zero. It stays null without sufficient telemetry, for a non-disk plan or with competing ownership. Even a large positive value may include unrelated allocations. **No admission credit follows from this number.**

## Linux checks

31 controlled checks covered buffer identity, reuse, changed or shared owners, missing readings, competing accounting, a negative headroom, restoration failures, cancellation, observer cleanup and thread boundaries. Two mock-fixture errors in early tests involved non-weak-referenceable and non-stable test owners. Both were corrected and the complete battery rerun.

Ten real dense solves (64 azimuths × two channels each) used a memory control and disk / traced / traced / disk alternation per geometry. All four per-solve solution digests and the fields matched exactly across each set. All eight observed admissions tracked the live matrix, with four successful restores. No width changes. No private-memory estimates on Linux. Temporary storage was RAM-backed so a file could be written without getting the planner's physical disk discount.

| Case | Disk median | Traced median | Disk peak range | Traced peak range |
|---|---:|---:|---:|---:|
| Nested dielectric, 1,120 unknowns | 1.75 s | 1.77 s | 137.8–138.5 MiB | 138.4–138.5 MiB |
| Airfoil, 2,996 unknowns | 11.35 s | 11.04 s | 283–289 MiB | 283–284 MiB |

Two pairs per geometry provide a smoke check. No speed or memory saving is claimed. The goal of the next native run is evidence for or against double counting at admission.
