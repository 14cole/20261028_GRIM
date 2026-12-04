# Dense recovery near the grant on a certified Automatic solve

The corrected public entry point at be90297 recovers the 382 GHz tilted strip at 5.25 and 6 GiB. It respects the forecast boundary at 4.825 GiB. This fixture also reproduces Claude’s concern about peak estimation. The quadratic Dense channel used up to roughly half a GiB more than its forecast on the original mesh. At the distinct 4.95 GiB control, the ordinary pre-admitted Dense assembly exceeded the grant before reaching the disk workspace check. The measurements show how much process residency can differ from the forecast.

## Numerical comparison

One certified Automatic job per fresh Linux process, four allocated CPU threads, both polarizations and 180 incident angles. The 13 GiB stock Dense reference used the same cubic mesh of 4,852 panels and 14,556 unknowns. The geometry, degree, connectivity and stored coordinates were checked independently using the mesh hashes. The process tree was sampled every 20 ms. The solver process also recorded Linux’s resident high-water mark. Every elapsed time includes the failed attempts and any controller restart.

| Grant GiB | Public product before scope fix | Public product with scope fix | Corrected peak GiB | Corrected wall | Worst field difference vs funded Dense |
|---:|---|---|---:|---:|---:|
| 4.825 | refused, 151 s | quadratic recovered twice, cubic declined twice | 4.455 | 514 s | no field |
| 4.95 | certified, 374 s, peak 4.803 GiB | ordinary Dense already admitted, later refused | **5.283** | 1,155 s | no field |
| 5.25 | refused, 568 s | certified, P2 and P3 Dense repriced | 4.865 | 357 s | 2.96e−14 |
| 6.0 | refused, 562 s | certified, P2 and P3 Dense repriced | 4.912 | 464 s | 2.98e−15 |

The cubic Dense forecast for the original mesh is 4.887316 GiB. At 5.25 and 6 GiB, the first-ranking order included Compressed alone. After it stalled, both P2 and P3 received separate admission receipts. Their residual storage forecasts were RAM for P2 and disk for P3. The P3 peak differed from the quoted maximum by −0.023 and +0.025 GiB, respectively. P2 was forecast at 3.6585 GiB and reached 4.1480 and 4.116 GiB. At 4.95 GiB the original admission already included Dense because neither backend fit in the preferred 80% of the grant.

At 4.825 GiB the controller correctly declined Dense for the original cubic mesh (4.8873 GiB) and for the finer cubic mesh (7.7395 GiB). Both quadratic solves had passed and both cubic Compressed builds stalled. No field was published. The longer failure is a user-visible trade-off when the quadratic solve can be recovered and the subsequent cubic confirmation cannot fit.

## Ordinary Dense exceeded 4.95 GiB before its live spool check

The previous snapshot certified this case on an Intel 6975P-C VM, while the corrected product refused on an Intel 8370C VM. Both originally admitted Compressed and Dense. The product emits a progress message for every newly admitted retry; this entire corrected job emitted zero, and its saved exception chain contains zero dense_retry receipts. Both over-grant phases were ordinary original-family cubic TE builds. The first followed a Compressed stall. The second began with Dense itself on the outer fallback. The new per-mesh admission did not authorize either.

The process tree first exceeded the grant about one second after each cubic TE channel began. The peaks were 5.112 and 5.283 GiB, and the spool calls first read 5.1120 and 5.2825 GiB. At linalg/dense.py line 192 the matrix has already been assembled. execution/dense_memory.py lines 191–192 read residency and determine remaining capacity, and line 202 rejects a disk residual when even one RHS will not fit. The external crossings preceded that call by 40.174 and 42.576 s. Linux's high water corroborates the maximum (5.28257 GiB). Every dense_retry_admitted value in OVERRUN_STAGES.json is false. The 15 intervals and the process-wide samples explain the additional wall time and restore ordering across the failed controller attempts. The experiment identifies the interval of allocation, not the responsible buffer.

| Pass | Mesh family | Degree | Backend/channel | Seconds | Entry RSS | Dense quote | Peak RSS | Max RSS before spool | Spool entry RSS | Outcome |
|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 8.0 | 2 | compressed TE | 65.3 | 0.130 | – | 1.506 | – | – | GMRES cap |
| 2 | 8.0 | 2 | dense TE | 57.0 | 1.236 | 3.659 | 4.161 | – | – | completed |
| 3 | 8.0 | 2 | dense TM | 50.4 | 2.706 | 3.659 | 4.154 | – | – | completed |
| 4 | 8.0 | 3 | compressed TE | 88.1 | 1.296 | – | 2.256 | – | – | GMRES cap |
| 5 | 8.0 | 3 | dense TE | 41.2 | 1.955 | 4.887 | 5.112 | 5.112 | 5.112 | spool refused |
| 6 | 4.0 | 2 | compressed TE | 86.0 | 1.897 | – | 2.251 | – | – | GMRES cap |
| 7 | 4.0 | 2 | dense TE | 132.5 | 1.990 | 3.861 | 4.666 | 4.659 | 4.659 | spooled, width 84 |
| 8 | 4.0 | 2 | dense TM | 114.6 | 4.666 | 3.861 | 4.666 | 4.666 | 4.666 | spooled, width 81 |
| 9 | 4.0 | 3 | compressed TE | 109.8 | 2.004 | – | 2.396 | – | – | GMRES cap |
| 10 | 8.0 | 2 | dense TE | 65.0 | 2.125 | 3.659 | 3.529 | 3.529 | 3.528 | spooled, width 180 |
| 11 | 8.0 | 2 | dense TM | 51.8 | 3.528 | 3.659 | 3.529 | 3.529 | 3.528 | spooled, width 180 |
| 12 | 8.0 | 3 | dense TE | 43.6 | 2.125 | 4.887 | 5.283 | 5.283 | 5.282 | spool refused |
| 13 | 8.0 | 3 | compressed TE | 87.9 | 2.125 | – | 2.367 | – | – | GMRES cap |
| 14 | 4.0 | 2 | dense TE | 73.2 | 2.191 | 3.861 | 4.869 | 4.869 | 4.869 | spool refused |
| 15 | 4.0 | 2 | compressed TE | 81.0 | 2.199 | – | 2.320 | – | – | GMRES cap |

## Public entry regression

The first product snapshot 32ee9e1 verified to the byte against six changed solver files but its scope test incorrectly treated the normal serial run as a worker with an external booking. The fresh runner enters memory_allocation_scope even for a desk job with a single frequency. At 5.25 and 6 GiB the uncorrected product finished neither certified job. The first 4.825 GiB artifact exposed the defect on two typed GMRES stalls with an affordable quadratic Dense quote and no reprice receipt. The corrected product distinguishes the serial remaining grant from actual externally budgeted work. All numerical jobs use run_fresh, the entry point used by the GUI.

## Provenance and limits

First product snapshot was tested in Actions run 47398033819 (evidence c95f361). Corrected checkout is be90297af42a85abd40644fa5adbff9c865e777d, Actions run 47399330517 (evidence 7c29a1c). Source provenance is recorded in verified_sources.json; the corrected runner log also records its exact detached product commit. Linux runners contain either AMD EPYC or Intel Xeon hardware, each with two physical cores and four SMT threads. The jobs did not run on the same physical host. The elapsed times measure the work charged. Host differences prevent a paired speed comparison. Four assembly threads were explicitly requested to match the original 4.8873 GiB quote. The body and reference were supplied by earlier studies. Coverage is limited to one body and hosted Linux systems. Windows and physical 32 GiB coverage have to be assessed separately.

MARGIN_EVIDENCE.zip contains the per-job results, 20 ms samples, tagged admissions, raw fields for every publication, the independent funded reference, the measured mesh hashes, the candidate input, hardware and source records, and reproducible scoring scripts. For rerunning, the workflow is .github/workflows/dense-margin-study.yml on the evidence branch and PLAN.md specifies the grants.
