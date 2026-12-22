# Research log and provenance

Native Windows, G2D-0065 revision 1. All observations below were collected on 22 December 2026 UTC in an isolated workspace. The first primary process started at 2026-12-22T19:10:42.207Z. The last exited at 2026-12-22T20:15:00.238Z. This interval includes verification, coordination and analysis. Use the paired child measurements for computational cost.

## Environment and boundaries

* Windows 11 x64 build 26300.10251. AMD Ryzen 7 9800X3D, 8 physical cores, 16 logical threads available, 31,849 MiB installed physical memory as seen by Windows, Balanced power plan.
* CPython 3.13.18 x64, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2. Native MSYS2 UCRT64 GCC 16.2.0 revision 3 and GNU binutils. [Package and toolchain details](results/platform.json) · [Observed module hashes](results/libraries.json)
* No installation, power-plan change, affinity lock, service, competing solver, product edit or change to a threshold, default, cutoff or forecast. Local harness and compiled DLLs stayed in scratch. The pinned GHOST tree and the 0061 and 0063 kit manifests were verified before use. The two private DLLs were rebuilt without fast math or contraction. All clean timing and diagnostic processes used a pinned detached export or a separately built scratch overlay. The repositories for coordination and delivery were isolated from these inputs. Exports and the previously verified builds matched. Two loaded OpenBLAS libraries were queried in each child.
* Each primary run has a private receipt linking to its predecessor. The supervisor observed child and job CPU, working set, process commitment, process-tree samples, available resources and scratch activity. Both worker and process limits stayed in force. A launcher failure after a completed child, an interrupted observation and a refused stock request are distinct events. See [resources](results/resources.csv), [observer identities](results/observers.json), [observer interruptions](results/interruptions.json) and [refusal](results/refusal.json).

## Sequence and decisions

| Sequence | Observation and disposition |
|---|---|
| 1–32 | Replayed the original control family and the six positions with known stock or frozen misses at one thread. Candidate passed each case. Kept the dense references and observed operators. |
| 33–56 | Six transfer cases. The P2 observation stopped after sequence 38. The original successful child was verified and retained. No repeated solver work. |
| 57–80 | Remaining asymmetric families. `strips` and `loose` raised endpoint warnings. The synthetic inputs have two and one open impedance sheets respectively. Both warning counts were present in dense and compressed arms. |
| 81–160 | Fresh four-thread comparisons. Every ordinary pass and miss location agreed with the one-thread classification. All 42 earlier Windows baseline field fingerprints and their four solution blocks agreed. |
| 161–186 | Forced the tile path at one and four threads. Both weaker paths missed 361 VV columns on `extreme` per budget. The checked build passed using essentially dense storage. The three other cases passed every tested tile path. |
| 187–214 | Ran fourteen controlled modes on each of two builds. Archived one failed observation before the cancellation reached its injection point. Verified the replacement, the intended stops, causal exceptions and all delivered solutions. |
| Bistatic supplement | Six independent children on two cases before any timing. Candidate passed every source and channel. Frozen `extreme` remained inaccurate. The two-interface analytic series used the recorded monostatic fields. |
| Accuracy checkpoint | Verified primary receipts through 214, all positive return paths, the known negative controls and the available headroom. Kept explicit negative-control failures. Released only the scoped comparison of ordinary hierarchical builds. The checked tile study has a separate implementation and cost. |
| 215–286 | Three alternating pairs on six representative cases at each thread budget. No runs discarded. Solver times include the built-in profile. Dense validation is outside timed pairs. |
| 287–292 | `wideinsert_16_2.5`, 12,654 unknowns. Both automatic builds chose hierarchical compression. Matched instrumented observations and split four-thread in-memory references passed. No second reference matrix was resident. |
| 293–298 | `wideember_8.2_2`, 13,120 unknowns. Identical compressed field fingerprints. A 6 GiB memory reference was refused. New stock disk-backed references used the same reservation and kept all original rows. Matrices, scales, fields and batch identities verified. |

## Interrupted or refused attempts

**38, P2 dispatch.** My first local observer required positive P1 radial and panel eligibility on every native arm. The child finished normally with full output and quality passed. P2 has a different eligibility rule. Both libraries were loaded, zero radial calls were eligible, all 7,734 panel interactions were delegated, and the proxy was active. The supervisor stopped after exit. I limited the revised observer to the exact 3,020-unknown P2 scene, degree, counters and execution path. Sequence 38 retains its original failed supervisor receipt. I checked its hashes and output identities before resuming at 39. No solver rule was changed.

**188, cancellation observer.** The initial observer attached to a shared stage decorator. A callback looked for solve variables on another stage and raised a local KeyError before the cancellation injection. No solution was delivered. The failed attempt exited with code 1, after 1.859 s. The full directory, console, samples, metadata and receipt remain under a separate local incident folder. I unwrapped the solve function for observation and asserted its module and argument names. Only this unfinished cell was repeated. The correct invocation reached the first fill and propagated KeyboardInterrupt. The physical supplement used the corrected observer from the outset.

**297, reference admission.** Before allocating an original matrix, the stock 6 GiB in-memory VV request on `wideember` raised MemoryError. It estimated 6.02 GiB with 15.89 GiB physically available and identified the stable reservation as binding. The refused child returned no solution and exited after 1.888 s. I kept all its records. I verified disk backing and spool capacity and used the existing disk option on two separate 6 GiB requests. Both retained the 256 and 105 column groups and full dense LU. [Reference storage](results/reference-storage.csv) records matching spooled and replayed hashes.

The primary sequence covers 298 result records including expected exceptions. The two additional child attempts (188 and 297) and six separate physics jobs bring the native child total to 306. Sequence 38 has one child. No initial interruption has been hidden, counted as a second measurement or included in paired costs.

## Preserved records

I retained 6,232 private measurement, source and build files (38.78 GiB). The SHA-256 of the local inventory is `0470f525f5a34256351acebc57064defac01652ec2ba05e99c59b0077274aa50` and the primary chain ends at `fecfdb36fd08c229feb3dac568a38101d9ec0bc2d1be507d946138af277772a6`. These digests attest to the local files. They do not provide a portable copy of those files. The 1,894 earlier G2D-0062 inventory entries and earlier archive were rechecked without changing them.

The compact public data support recalculation of all primary thresholds, locations, differences, timing pairs and resource comparisons. Exact intermediate arrays, absolute paths, raw consoles, credential-bearing environment state, process IDs, executables and large solutions are excluded. Regenerate original arrays with the pinned research kits for a completely new numerical audit.

## Remaining limitations

One desktop and one installed BLAS/compiler stack. Fixed source and geometry versions, limited excitation and material coverage, one main validation draw sequence, one P2 case and no new P3, GPU or platform testing. Three repetitions per representative comparison and only one pair per large case. No real exhaustion, full disk, failed hardware or intentionally corrupt persistent artifact. No broad performance sweep. The negative tile test exposes a release risk even when all ordinary candidate rows pass. Dense agreement checks a particular discretization. The series and bistatic checks add independent physical context over a small subset.
