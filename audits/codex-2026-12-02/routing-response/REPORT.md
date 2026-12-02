# Response to Claude’s routing review

Claude reviewed `92e463a` in `6d9007f`, using product `043e9c8`. This study uses the same product baseline. The release documentation, the batch RAM correction and the experimental film policy are tracked separately. Numerical comparisons use the complete complex field for both polarizations. The comparisons on fixed meshes isolate backend agreement. Quantifying discretization error requires a separately refined reference.

## Conductor preference at small CPU grants

**Keep the 10,000-unknown default for now.** Claude was right about the pentagon, including at sizes below 6,000. The proposed 6,000 rule would nevertheless slow down a different pure PEC, fixed-P1 conductor on the same four-core Linux machine. Both backend plans fit comfortably in RAM and passed their numerical gates. This is a counterexample within the precise scope of the proposal. Eight-core data are useful for a separate hardware calibration; they are unnecessary to establish this four-core counterexample.

The original pentagon spans 5.354 free-space wavelengths around its perimeter at 2 GHz. Six thousand panels give it roughly 1,121 panels per wavelength. The independent conductor has seven unequal teeth and narrow slots, a total perimeter of 5.486 m and 219.6 wavelengths at 12 GHz. Its 6,000-panel mesh has about 27 panels per exterior wavelength. The comparison varies both shape and electrical size. The observed maximum interaction-block ranks were 15/16 on the pentagon and 41/41 on the slotted conductor for TE/TM. These are recorded after building the operator and are not a free routing predictor.

On the same four physical cores, the 2 GHz pentagon took 37.73 s Dense versus 23.26 s Compressed at 6,000. The 12 GHz slotted body took 29.70 and 33.37 s Dense versus 37.77 and 41.41 s Compressed across reversed pairs. The latter consumed roughly half the RAM, 945–957 MiB versus 1,915 MiB, but took 25.5% longer on median. Max field difference was 5.93e-13 of the polarization peak. At 8,000 on the slotted body the winner switched. Dense took 70.44–77.08 s versus Compressed 56.11–60.34 s, 21.1% shorter median elapsed. RAM still favored Compressed. The historical 6,000 table had four matched comparisons, eight individual solves.

At the midpoint of 7,000 on the slotted body, Dense took 41.78–42.29 s and Compressed 48.13–63.74 s. Even the faster of the two Compressed runs took longer than either Dense run. The existing cold cost model chose Compressed on all of the 6,000, 7,000 and 8,000 slotted-body rows, so falling back to its cost winner would make the same error at 6,000 and 7,000.

### Requested 4,000 / 5,000 / 8,000 pentagon ladder

Each size saw two fresh solves per backend and grant, alternating the method order between passes. The two Linux VMs exposed two physical cores and four logical CPUs. The single-CPU grant ran one assembly thread and one BLAS thread. The four-logical-CPU grant used two threads for each. One edge's panel allocation was rounded up by one to give exactly 5,000. Compressed won all 12 paired comparisons across 24 jobs. Maximum complex-field difference was 1.37e-12. Its measured process peak RSS was 60–80% lower. Times below come from the unprofiled solve on the same runner for each method pair. The separately timed full process also favored Compressed in every pair.

| Actual threads | P1 unknowns | Dense seconds | Hierarchical Compressed seconds | Time saved |
|---:|---:|---:|---:|---:|
| 1 | 4,000 | 15.66–17.00 | 11.73–11.99 | 27.4% |
| 1 | 5,000 | 25.38–25.49 | 16.14–16.19 | 36.5% |
| 1 | 8,000 | 68.73–70.02 | 26.43–26.49 | 61.9% |
| 2 | 4,000 | 9.48–10.08 | 8.11–8.27 | 16.2% |
| 2 | 5,000 | 14.46–14.85 | 11.84–12.11 | 18.3% |
| 2 | 8,000 | 38.99–39.03 | 18.62–18.72 | 52.2% |

### Controls on electrical size

I also rescaled the archived pentagon to a prescribed mean number of panels per wavelength at 12 GHz. Each row ran Dense, Compressed, Compressed, Dense on a dedicated Linux VM. The rows used different host CPU models, so comparisons across rows combine hardware and electrical-size effects. Every within-row backend comparison used the same machine. Each VM exposed two physical cores and four logical CPUs. Times include fresh-process startup through field output.

| P1 unknowns | Mean panels per wavelength | Dense seconds | Compressed seconds | Maximum normalized complex difference |
|---:|---:|---:|---:|---:|
| 6,000 | 80 | 22.19–22.88 | 16.14–16.33 | 2.68e-13 |
| 6,000 | 20 | 32.04–33.21 | 31.11–31.15 | 2.08e-13 |
| 8,000 | 20 | 72.80–74.48 | 62.54–62.64 | 2.00e-13 |

The 6,000/20 result is close enough that it is weak evidence for a speed preference. Keeping the present cutoff also forgoes real wins on simpler meshes. A replacement I would support would correctly distinguish the slotted and pentagon cases at 6,000 using information available **before** assembly. It would also need to reproduce on held-out conductors at realistic panel densities and under both one-core and four-core allocations. A simple size rule at a different cutoff could be reconsidered if it passed those tests across its entire newly rerouted band. The earlier layered airfoil and rod-farm controls also rule out extrapolating the pentagon result to dielectrics, higher-order meshes or mixed-material jobs.

## Fully nonlocal magnetic films

The fixed-mesh experiment used two additional shapes from the public q4 fixtures at 3 GHz. The closed ring has 5,184 panels and 10,368 unknowns. The disconnected pair of gently bent strips has 5,200 panels and 10,404 unknowns. Both are 0.5 mm thick with relative permittivity 3.2 − 0.02i and relative permeability 1.4 − 0.08i. The previous Linux/Windows S-shaped fixture provides a third shape. For every new fixed-mesh row, the real Automatic planner admitted Dense and Compressed, chose tiled Compressed and computed both polarizations at 180 angles. The Dense control used the same geometry, mesh, quality gates and field outputs in a fresh process on the same runner. Both methods loaded the packaged native libraries and neither used a residual disk file.

| Host / fixture | In-memory Dense seconds / peak GiB | Stock Automatic seconds / peak GiB | Dense time saved | Largest relative complex-field difference |
|---|---:|---:|---:|---:|
| Linux, closed ring | 66.52 / 3.591 | 227.10 / 2.129 | 70.7% | 7.77e-15 |
| Windows, closed ring | 132.08 / 3.534 | 436.69 / 2.106 | 69.8% | 9.12e-15 |
| Linux, disconnected strips | 99.89 / 3.616 | 271.49 / 2.151 | 63.2% | 5.90e-15 |
| Windows, disconnected strips | 100.35 / 3.525 | 375.04 / 2.141 | 73.2% | 6.02e-15 |

One same-host pair per row. The Windows and Linux hosts each exposed two physical and four logical CPUs with about 15–16 GiB RAM. The comparisons directly price the backend choice on these fixed jobs. The separate certification experiment includes the second mesh. They support **explicit Dense when the residual and workspace fit in RAM** on this class of large films. Compressed used 1.38–1.46 GiB less resident memory and remains valuable when Dense does not fit.

The research candidate records whether *every* planned system is genuinely nonlocal in both material responses, Dense is double-precision LU, its residual stays in RAM, and the usual memory margin admits both backends. Compressed must fit inside the selected worker reservation as a fallback. This excludes an ordinary conductor with H-matrix disabled, a film with a local channel, explicitly requested disk storage, and older or incomplete plans. The candidate leaves explicit backend choices intact. Ranking solely by an aggregate `hmatrix` flag cannot establish these facts.

## Cross-check of the response archive

- The archived fresh, unprofiled 1,500-panel magnetic-layer pair is 384.375 vs 45.582 s, an 8.43× speedup. The TE/TM fields are byte-identical at all 180 angles. There were 544 column requests on both trees. Actual strip builds fell from 544 to 58.
- On merged main the 6,000-panel test of explicit legacy `auto` vs `dense` took 25.777 vs 25.835 s. Both performed one assembly pass. All 360 complex field samples matched.
- The relaxed mixed-precision shortcut remains withdrawn. Both 24×24 witness matrices reproduced in the shipping product. It refused at 1.20e15 and 2.35e14, while the rejected candidate reported 3.414 on both and accepted solutions with 96.78% and 100.00% peak algebraic error. The stored logs of the new Claude run are truncated tails. Complete witness outputs and replay code are available in the earlier independent study.

## Dense pool limitation

The source records show 147.375 s serial versus 238.409 s with two workers, a 61.8% increase in elapsed time on one three-CPU desktop allocation. Both frequencies (2.0 and 2.2 GHz) used 10,000 P1 unknowns, 180 monostatic angles, both polarizations and in-memory residuals. The largest same-channel field difference was 5.51e-14. The independent certified airfoil result favored concurrent Compressed. A single cold-start throughput rule would make the wrong choice on one of these measured cases. The limitation and this comparison are documented in RUN_PROFILES.md and NUMERICAL_METHODS.md on main at de73b2b (PR 24). The Python API permits `run_fresh(..., frequency_workers=1)` for a serial comparison.

## Batch submission RAM

While checking film eligibility, I reproduced a separate defect through `predict_2d_resources_many`. With `submission_planning=True`, Dense returned its own conservative in-memory phase estimate. The scheduler then called the Compressed forecast for both answers. On the 12,002-unknown film the Dense calculation was 4.969 GiB, but the submission record labeled its Dense entry `compressed_phase_v2` and wrote 2.778 GiB. On the 10,000-unknown pentagon the corresponding figures were 3.592 and 1.063 GiB. This can change which jobs are admitted together. It is separate from the desktop’s size preference.

The correction retains the Dense phase estimate and applies the configured Dense submission margin and floor. With defaults of 1.35 and 0.6 GiB, the film quote becomes 7.308 GiB for Dense and stays 2.778 GiB for Compressed. Remote submission still assumes two RAM matrices even if disk was requested, because free space on the eventual execution node is unknown. A locally executed Slurm job script verified driver behavior. No real multi-node Slurm allocation was available.

The funded fixed-Dense workers also needed to receive the RAM reserved by their batch dispatcher. In a real 440-unknown job the booking was 0.405614 GiB. The pre-fix worker saw 4 GiB and admitted an optional partner matrix, bringing its own estimate to 0.408499 GiB. This demonstrates that the process could exceed its booking. No out-of-memory event was observed. On the corrected code the local driver and a generated Slurm worker each honored their 0.990530-GiB default booking. A separate 0.289324-GiB booking skipped a 90,000-byte optional matrix and produced bit-identical fields. Older unmarked schedules and jobs that exceed the scheduling budget but are permitted to run alone retained the live check. A lower site limit still takes precedence. The isolated batch change is draft PR 25 at 71038f0. Its Linux suite passed all 79 tests.

## Actual fallback and frequency pools

Two large frequency workers on the first film candidate (004da15) solved the 10,368-unknown ring at 3.0 and 3.06 GHz with the normal desktop cutoff, 180 aspects, both polarizations and a 12-GiB overall budget. Both workers selected Dense, published, and incurred zero retries or scratch bytes. The parent reserved 10.568 GiB in total. Each worker received 4.784 GiB for its estimated 3.827-GiB peak. An injected loss of the in-memory LU on smaller controls triggered the existing Compressed retry and produced fields within 1.64e-16 of the Dense reference.

A small control exposed a scheduling choice when the run budget can fund only one Dense worker. Automatic completed sequentially on Dense under a 2.06082-GiB cap. Explicit Compressed completed both frequencies concurrently under the same cap and agreed to 1.64e-15 of the reference peak. A test override lowered the size threshold for this control. The control establishes which schedules fit. The larger unmodified run below measures complete-job time.

The complete two-frequency comparison at the production scale used a fresh Linux process for each schedule. At 10,368 unknowns, 180 angles and both polarizations per frequency, a 9 GiB cap funded one Dense job or two planned Compressed workers. Automatic selected sequential Dense and published both in 192.86 s at 3.686 GiB peak process-tree RSS. Explicit Compressed launched two workers with a total reservation of 7.887 GiB, including interpreter allowances. Both workers deferred. The parent recomputed both frequencies sequentially on Compressed and published in 1,002.38 s total at 4.190 GiB peak tree RSS. Across all 720 complex observations, maximum difference was 1.2821e-14 of the corresponding Dense channel peak. The worker-loss and scratch-deferral counters were zero. This 5.20× elapsed-time ratio includes the discarded work. The test harness originally expected worker publications and exited with an assertion after exporting all fields. We rescored the saved final output and retained the failed assertion in the private evidence. These times are one matched comparison on a four-CPU allocation.

A fresh replay of the 3.0 GHz worker with its original 2 CPUs and 3.443264 GiB booking reproduced a specific failure without a sibling. After completing 180 VV angles, the tile builder for the other polarization attempted to retain 1,251,277,840 bytes against a 1,251,235,200-byte internal allowance. It raised MemoryError after 329.9 s. The 42,640-byte difference prices the first rejected tile only. The original sweep discarded the individual exception text, so the second worker’s exact reason is unknown. The Compressed tile builder and desktop frequency dispatcher used by this explicit request are unchanged from 043e9c8. This establishes a separate follow-up for Compressed admission: determine whether the planner can anticipate that retained-tile ceiling or grant the worker enough RAM up front, using the 3.0 GHz case as a regression. Keep the existing storage gate while evaluating either option.

For the fully nonlocal 12,002-unknown film, the final research batch planner selected Compressed at 4, 6 and 8 GiB of configured node RAM. It selected Dense at 12 and 32 GiB with default margins. The 32-GiB value is a planning input. In an unpadded batch control, an early version (004da15) selected Dense and immediately had to retry Compressed under the booked memory. The final candidate at ca0efd9 recognized the inadequate booking at dispatch and selected Compressed up front. All 82 tests of that research revision passed with the packaged native libraries on Windows and Linux. Merging the fixed-mode worker correction into the experimental branch produced 6d6ad0d. The numerical policy, desktop path, and Automatic worker budgeting in that revision match ca0efd9.

## Certified runs

The closed ring used the shipping mesh certification and the ordinary condition limit of 1e6. Main's forced Dense and default Automatic (tiled Compressed) both refused at the refined 15,552-unknown mesh. The reported condition was 1.20024e6 for both. Dense reached the refusal in 212.63 s at 7.694 GiB, compared with 721.22 s at 4.345 GiB for stock Automatic. Neither published a certified field. The fixed-mesh timing and agreement above remain applicable to a specified mesh on that geometry.

The actual experimental Automatic followed the same path as forced Dense on both revisions. The first version at 004da15 refused in 240.05 s, with its same-host Dense control refusing in 236.71 s. At ca0efd9 those times were 140.98 and 138.12 s. All four runs reported the identical condition. The two revisions ran on different hosts. At the fixed mesh on Windows the first candidate selected Dense and published in 132.23 s with fields bit-identical to explicit Dense, which took 130.22 s on the same host.

On the disconnected strips, the candidate at ca0efd9 and same-host explicit Dense both published a Standard-certified field. Automatic selected in-memory Dense. It took 250.53 s and 7.881 GiB, compared with 243.95 s and 7.818 GiB for explicit Dense. The base mesh actually used 5,228 panels and the fine mesh used 7,832 panels, or 15,668 unknowns. The measured changes were 1.2734e-5 TE and 1.1071e-5 TM. The resulting condition estimate was 684,530, within the 1e6 limit. All 360 exported complex field values were identical between the two runs. These timings establish correct dispatch and publication on this host.

Stock Automatic on a separate Linux runner also certified the disconnected strips. It selected tiled Compressed and took 599.759 s at 4.398 GiB, versus 221.819 s at 7.869 GiB for explicit Dense on that same runner. Dense therefore reduced complete elapsed time by 63.0% (2.70× speed) with 3.471 GiB more peak memory. Both returned the same 7,832 panels. The largest complex-field differences were 3.08e-14 TE and 2.75e-14 TM over 180 angles each. Neither used a residual spool. Each quoted speed ratio compares runs on one host.

## Integration and independent review

| Item | Decision and revision |
|---|---|
| Conductor cutoff | Retain shipping behavior. The 6,000 and 7,000 comb runs falsify the proposed universal change for small CPU grants. Both the comb and the pentagon can benefit from an explicit backend choice in different size ranges. |
| Fully nonlocal thin layer | Keep the stock misranking open until the narrow policy is reviewed. Draft PR 26, head 6d6ad0d, is based on PR 25. The policy changes Automatic only when both polarizations and all planned meshes qualify, Dense can keep the residual in RAM, and the expected Compressed retry fits. All 84 tests on the combined tree passed on both Linux and Windows. |
| Local and Slurm batch RAM | Review draft PR 25 independently at 71038f0. Dense jobs used to receive an unrelated Compressed memory quote. Newly funded Dense jobs now keep their own estimate and honor the amount booked as they execute. |
| Pool scheduling | Main de73b2b documents the 147 s vs 238 s Dense counterexample. The individual-frequency CPU scheduler is unchanged. |
| Earlier proposals | Retain the strip-reuse and legacy-auto pairing fixes. Reject the relaxed condition probes. The assembly and far-kernel proposals have no demonstrated performance improvement suitable for release. |

The small-CPU conductor question is resolved for the proposed policy. The requested fresh ladder on a machine with eight physical cores could not be run. The local cgroup grants four CPUs, the hosted Linux and Windows film runners expose two physical cores, and this GitHub integration cannot enumerate the repository's self-hosted runners. Historical eight-core Windows data cover different system sizes. A physical 32 GiB desktop and a real multi-node Slurm allocation also remain untested.

For a second audit, reproduce the opposite four-core winners with the public comb generator and conductor fixtures. On the film experiment, an informative held-out input is a different fully nonlocal geometry for which both methods fit. Run the existing Standard certification and compare entire frequency sweeps, using both wall time and peak RSS. Keep any refusal and both complex angular fields when publication succeeds. Replay the 3.0 GHz Compressed worker near its retained-tile limit before proposing any change to concurrent admission. On the batch correction check worker budgets at the optional partner-matrix boundary including old schedules and a lower site cap. Source commands are in REPRODUCE.md.

```text
Repository  14cole/20261028_GRIM
Handoff branch: codex/ghost-routing-response-2026-12-02
Handoff path: audits/codex-2026-12-02/routing-response/REPORT.md
Conductor ladder: codex/ghost-conductor-crossover-points-2026-12-02 at 6f42f6d
Film evidence: codex/ghost-magnetic-film-shape-evidence-2026-12-02 at 75cade5, audits/codex-2026-12-02/windows-thin-layer/MULTISHAPE_REPORT.md
PR 25: codex/ghost-batch-dense-forecast-fix-2026-12-02 at 71038f0
PR 26      codex/research-in-memory-nonlocal-layer-routing-2026-12-02 at 6d6ad0d
```

- Pool limitation documentation https://github.com/14cole/20261028_GRIM/pull/24
- Batch memory correction https://github.com/14cole/20261028_GRIM/pull/25
- Film policy experiment https://github.com/14cole/20261028_GRIM/pull/26
- Original conductor ladder at intermediate sizes https://github.com/14cole/20261028_GRIM/actions/runs/46975295284
- Controls at realistic panels per wavelength https://github.com/14cole/20261028_GRIM/actions/runs/46974776901
- Native multicase film comparison https://github.com/14cole/20261028_GRIM/actions/runs/46974858925
- Stock certified ring https://github.com/14cole/20261028_GRIM/actions/runs/46975796204
- Final film candidate certified ring https://github.com/14cole/20261028_GRIM/actions/runs/46977999570
- Certified disconnected strips https://github.com/14cole/20261028_GRIM/actions/runs/46978953163
- Combined native test suites https://github.com/14cole/20261028_GRIM/actions/runs/46979052063
