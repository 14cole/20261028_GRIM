# Windows qualification of the managed OpenBLAS 0.3.34 distribution

**Decision. Keep the Windows distribution on its current installer pending a sufficiently funded large-factorization test.** The managed environment passed the full GHOST suite and reproduced the ordinary certified field. Two Windows channel runs reached the existing disk-residual memory check before either could enter the 23,319-order LU. Windows qualification of that factorization remains open.

Product tree was `b541b71`. All four runs used Windows Server 2025 x64. The three numerical workers were hosted AMD EPYC 7763 machines with two physical cores, four logical CPUs, and approximately 16 GiB of physical memory. The separate unit test host reported an EPYC 9V74. No installer or production file changed.

| Case | Outcome | Elapsed | Peak process-tree RSS |
|---|---|---:|---:|
| Funded lossy magnetic pentagon, 3 GHz, stock | Certified, 606 panels, both polarizations | 4.00 s | 167.5 MiB |
| Same job, managed | Certified, same panels and angles | 4.11 s | 157.8 MiB |
| Full GHOST suite, managed | 121 passed | 15.51 s test time | Unmeasured |
| Certified 15 GHz channel, 13 GiB grant, managed | Nine intermediate fields, then a memory refusal | 1,980.3 s | 8.28 GiB |
| Same 15 GHz channel, submitted P1 mesh alone, 13 GiB grant, fresh managed process | Exact mesh confirmed, same memory refusal | 239.1 s | 8.26 GiB |

**Ordinary field.** Over all 180 angles, the maximum complex difference divided by the stock peak was 1.34e-15 VV and 2.38e-15 HH. Both versions passed the quality and mesh checks. Stock used CPython 3.11.9 with the SciPy 1.17.1 wheel’s OpenBLAS 0.3.30, which selected Haswell. The managed build used CPython 3.11.18 and its OpenBLAS 0.3.34 selected Zen for this fixture. Both ran with two BLAS threads and loaded GHOST’s distributed `ghost_far.dll` and `ghost_table.dll`. Each timing is one observation.

**Actual numerical provider.** The live SciPy import table for `_flapack` pointed to the verified `openblas.dll!zgetrf_` via `liblapack.dll`. Hashes of all three loaded files matched the managed lock’s binaries. The OpenBLAS DLL SHA-256 was `d0073463ce449d6bb4a3f720b1ebf8a858b49ca2e376271585a7f75f6a1795d8`. Both long jobs reported Haswell and two threads at entry to the public request. Neither called the target LU, so a thread count inside that LU could not be observed.

**Long jobs.** All nine returned certified-job stage arrays agreed with their archived references. The worst relative error was 1.203e-14. The last event was a Python `MemoryError` in `dense_memory.admit_spool` before factorization. Its text was “Dense disk residual workspace no longer fits the remaining solve RAM budget.” No final field was published. The fresh submitted-mesh test retained normal mesh grading, confirmed all 23,319 ordered panels by digest `878f141c41918e6bed97fc7220d6c6b977fa0bf020eb45970793e861e5ceb930`, and stopped at the same admission check. At exception capture, working set was 8.23 GiB and the OS reported 5.29 GiB available. The two exit codes were 1 for the two Python exceptions. A native crash was not observed.

**Next test.** Use a Windows host with enough physical memory and an admitted grant to reach the two verified LU entries and returns on that exact submitted mesh. Compare all 180 complex fields for each polarization. A physical 32 GiB workstation and the managed environment’s installer and upgrade path are untested. The managed package requires a separate distribution decision and the high-order Windows stock case was never run.

**Evidence.** Run `python score_windows.py` here to re-score the original ZIPs and regenerate `results/summary.json`. The funded pair, suite and first Windows channel were GitHub Actions run 47703282065 (`b7637e6`). The fresh submitted mesh alone was run 47706990162 (`ea334e0`). The small Windows suite is a single run. The field comparisons use same-mesh references.

| Archive | Artifact ID | SHA-256 |
|---|---:|---|
| funded.zip | 16009862788 | 9ca037db2c17565a18998f8b706e2c5014a618a116d663d285869b4edc1a0f78 |
| suite.zip | 16010192197 | 2e9dbe7f837fd8d875446b41feaf5f29df1d0b03b649909870350b1ade5ed97c |
| channel.zip | 16010464526 | c023e2713e56b629b28bab15e8d948476e48f01831fda0d0f11103f16fa3fa15 |
| specified.zip | 16011526845 | 8ed45573a27eee72091737c9240100cd5689ccc557656b81fa095007ca1360c5 |
