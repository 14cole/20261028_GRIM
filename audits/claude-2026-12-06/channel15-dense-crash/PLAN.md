# Plan: 15 GHz forced-Dense process failure on the 5.65 m asymmetric channel

Written and committed before any run of mine. Before writing it I had read, on Codex's branch
`codex/ghost-p23-direction-checks-2026-12-06` at 0b893dc: README.md (which includes Codex's result
prose and tables), make_channel.py, measure.py, cert.py, observe_refine.py, the geometry
`results/channel15/case.geo`, and the last lines of `results/channel15_ref/terminal.log`.
I had NOT opened any `results/**/*.json`, `*.jsonl`, `*.csv.gz` or `*.npz`, nor Codex's review REPORT at 31d3c4a.

Host: Linux x86-64, glibc 2.39, 4 logical CPUs, ~15 GiB container, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1.
Windows / macOS / 32 GB desktop: not available, not tested.

## Part A. The forced-Dense run

Subject: 414bb11, from a `git archive` export (never the working tree). Geometry: Codex's case.geo, byte-copied.
Request: certified entry (`solve_monostatic_rcs_2d_certified` through `run_fresh`), EFFICIENT_DEFAULTS,
factorization=dense, 15 GHz, meters, 13 GiB grant, 4 assembly threads and 4 BLAS threads, 180 monostatic
angles (0..358 step 2), both polarizations, one fresh process, nothing else heavy running.

Instrumentation (my own scripts, no numerical intervention):
- outer `launch.py`: starts the child with PYTHONFAULTHANDLER=1 and core dumps enabled, child stderr and stdout to
  files, samples root and tree RSS plus host MemAvailable every 0.1 s into a line-flushed CSV, and writes the child's
  true return code (negative = signal) and the kernel log tail on exit.
- inner `inner.py`: `faulthandler.enable(all_threads=True)` to a file; all-thread Python stacks dumped to a file every
  5 s (last dump before death = last known phase); fsynced event lines for each mesh (panels, nodes, degree, endpoint
  digest), each polarization start/success/failure, each Dense admission decision and each progress message.
- If a core file is produced: native backtrace of all threads with gdb.

Classification (decided now):
- PUBLISHED: runner JSON has outcome published, child return code 0.
- ORDINARY REFUSAL: runner JSON has outcome raised with a Python exception, child return code 0.
- ABNORMAL TERMINATION: child return code nonzero or negative, or no runner JSON. Subclass by signal;
  SIGKILL with a kernel OOM line or MemAvailable near zero is "memory kill", distinct from SIGSEGV/SIGBUS.

Then:
- If abnormal: run once more to see whether it dies at the same stage (same mesh, degree, polarization, top Python
  frame). Isolate the smallest stage that fails on its own (fixed mesh, one degree, one polarization, the one
  operation). Run that stage on current main b541b71. Propose the smallest fix only if the failing operation is
  identified and a witness passes with the fix and fails without it; fix goes on a research branch, not main.
- If not abnormal: report last completed stages, time, peak tree RSS, minimum MemAvailable, and the platform
  differences from the hosted runner. Compare the published fields (if any) against nothing of Codex's (they have
  no full-job reference); compare against Codex's fixed-mesh 4,228-panel cubic TE Dense field where the mesh matches.
  One clean run is one clean run; I will not call the hosted failure spurious on that basis.
- In either case, state the peak tree RSS against the 13 GiB grant. Tree RSS above the grant is a finding by itself.

Time box: the hosted run died at 26 min 45 s. I allow 2 h per run.

## Part B. The archived Automatic trace (read, not rerun)

Question: within the single 15 GHz Automatic request, what differed between the two Compressed attempts on the
identical 35,586-unknown mesh?
Compare, from Codex's archived automatic.json / events / timeline and from the product source at 414bb11:
RAM allowance and remaining headroom at each attempt; backend options and tolerances; polynomial degree, polarization
and endpoint digest; the retry list / fallback available; who initiated each attempt (which controller path); the
failure text and where in the solve it failed; elapsed time of each.

Decision rule (fixed now): skipping the repeat is SOUND only if (1) mesh digest, degree, polarization and backend
settings are identical, (2) nothing the Compressed build depends on changed (allowance can only matter if the first
failure was a memory refusal or the build is budget-dependent in code), (3) the first failure is a deterministic
numerical stall, not a memory or transient failure, and (4) the second attempt had no fallback that the first lacked
whose availability depends on re-running Compressed. If any of these fails or cannot be established from the archive
and source, the answer is "not established", and I say which item.
I will rerun the hour-long Automatic job only if the archive cannot settle items 1-4.

## Deliverables
REPORT.md, scripts, raw diagnostics under this directory; reproduction command; handoff message.
main and Codex branches unchanged.
