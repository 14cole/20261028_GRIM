# Independent review of ordinary regional Dense admission

I found a reproducible gap in the first implementation (`cb027de`). Existing request accounting permits credit for the interpreter's baseline and excludes other allocations present at entry. The final disk-LU check separately charges the process's full resident size plus its retained worker reservation. If the entry RSS is appreciably greater than the forecast's 128 MiB allowance, the new matrix can fit the first rule and already exceed the second rule before the matrix is built.

`live_baseline.py` exercises the production ledger, both production admission functions, Linux process measurements and a 2,048-square Fortran-order complex128 allocation. It holds arrays outside and inside the request to give the two readings distinct, known roles. It bypasses full mesh planning and makes no electromagnetic field solve. The process reached 400.04 MiB with a 448.00 MiB grant. Contacting all pages of the 64 MiB matrix brought measured RSS to 464.10 MiB on the first implementation; the final spool refused. On `17d397d` the check refused before array allocation. The result files are `live_initial.json` and `live_final.json`.

On an exclusive request `17d397d` also applies the downstream process-based rule before allocation. Workspace for one RHS prompts a release and remeasurement. After the release, only the immediately required new matrix must fit both checks. This leaves room for transient buffers to disappear during assembly and preserves the eventual width decision at disk LU. The previous 4.95 GiB product trace from the original-cubic investigation records 5.14183 GiB as entry RSS plus matrix and 5.08432 GiB at spool entry, a 58.9 MiB difference. Entering an existing-buffer assembly avoids the new allocation check. A shared-interpreter request keeps its existing ownership-aware test.

`check_ordinary.py` drives the real predicates with deterministic readings to isolate grant, baseline, retained pages and simulated trim effects. With a 445 MiB grant, baseline 280 MiB and live RSS 395 MiB, an ineffective release causes a refusal before allocation. Giving the same simulated release 128 MiB of reclaimable pages lets both gates admit. These records are `initial.json` and `final.json`. They exercise the endpoints of the new predicate. A hypothetical refusal from setting a high geometry floor without an initial forecast that admits it is not a supported product counterexample.

The checks run on Linux. They cover a regional, ordinary Automatic disk plan and the specific new allocation. They do not establish a hard process-wide peak over assembly, worker overlap, all formulations or Windows.

```sh
OPENBLAS_NUM_THREADS=1 python live_baseline.py /path/to/tree
OPENBLAS_NUM_THREADS=1 python check_ordinary.py /path/to/tree
```

I also scheduled a peer ledger to enter during the second OS reading in the original raw-process check. On `17d397d` both request-owned checks admitted, but whole-process usage across the two requests triggered a refusal. The revised `7fcbf40` rechecks whether the process is still exclusive after reading it. `peer_transition.py` now admits on both request-owned checks; `peer_final.txt` records the result. The real allocation witness still rejects before allocating on this revision (`live_7fcbf40.json`). Its targeted suite passed all 11 test methods.
