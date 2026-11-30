# Tighter mesh certification on small P1 jobs

**The shipped public Automatic entry point can certify a field outside both experimental targets, even when all six comparison limits are tightened and the requested refinement factor is the shipping 1.5.** The controlling error was TE in the trials below. Comparing the accepted P1 field with P2 on the identical panel endpoints also passed on several inaccurate P1 outputs. Actually publishing the higher-order field and checking it independently is a different policy.

## Setup

We started with two earlier independently drawn closed PEC contours. The asymmetric four-edge kite has a 35° tip, 60 mm sides from that tip, and its rear at (110,4) mm. The slotted eight-edge contour has a 0.36 mm mouth. We used axis-aligned and rotated versions of the latter. Exact inputs live in each run. Every solve used both polarizations, 180 distinct monostatic directions (0,2,…,358°), and public GHOST at main `0ebf027`. A separately identified arm on the rotated notch used the one-file P1 integration candidate from `f46096f`. Its results are excluded from the native six-limit witness counts. The earlier independent P1 quadrature failure occurred on both original-process N=0 rotated-notch attempts, each subject to a 12 s cutoff.

The preregistered initial sweep changed the maximum complex-field limit while keeping the other Standard limits, and an additional arm tightened the complex RMS limit as well. A separate series exercised the full six limits used by Claude. For target T, the complex maximum and RMS limits are T and T/2, dB maximum and RMS are 100T and 20T, and phase maximum and RMS are 1000T and 200T degrees. All comparison floors, the 1.5 refinement factor, production conditioning and quadrature gates, and Automatic backend selection were retained. All cases in the decision table used these full limits. Standard and Tight as exposed to users are different presets.

The independent error metric is max over angles of |published complex amplitude − reference amplitude| divided by the reference channel's peak. For 4.2 GHz, the primary is independently strongly graded P3, cross-checked against two separate original-edge P3 meshes. For the frequency sweep, the primary is a fixed N=144 per original edge P3 solve, checked against N=96 P3. At the failing frequencies there is also an N=144 P2 check (the independent graded P3 control at 4.2 GHz already supplied the second mesh family). All references are generated separately from the Automatic path and retain the same physical geometry. For the two notch orientations we used N=92 P3 with N=64 P3 and N=92 P2 cross-checks. These are within-formulation numerical references. Discrepancies quoted as outside policy exceed both the threshold and the observed spread in reference fields.

## Counterexamples at the full policy

| Frequency, input N and target | Realized P1 base→fine panels | Measured change TE / TM | Published P1 error TE / TM | Ungated estimate, worse channel | Same-panel P1–P2 six checks, both channels | Actual P2 error TE / TM |
|---|---:|---:|---:|---:|---|---:|
| 0.85 GHz, N=0, 1e−3 | 36→44 | 6.44e−4 / 1.48e−4 | 1.036e−3 / 2.80e−4 | 2.90e−3 | pass | 2.78e−4 / 9.90e−5 |
| 1.5 GHz, N=2, 1e−3 | 28→32 | 6.48e−4 / 3.46e−4 | 1.940e−3 / 6.44e−4 | 4.53e−3 | TE fails | 4.19e−4 / 2.49e−4 |
| 2.55 GHz, N=0, one-third length, 1e−3 | 36→44 | 6.44e−4 / 1.48e−4 | 1.036e−3 / 2.80e−4 | 2.90e−3 | pass | 2.78e−4 / 9.90e−5 |
| 3.5 GHz, N=6, 1e−3 | 44→56 | 9.85e−4 / 1.90e−4 | 1.118e−3 / 2.88e−4 | 3.61e−3 | pass | 2.34e−4 / 1.08e−4 |
| 4.2 GHz, N=33, 1e−4 | 152→220 | 7.51e−5 / 3.15e−5 | 1.176e−4 / 5.18e−5 | 1.68e−4 | pass | 3.25e−5 / 1.77e−5 |

Positive N requests a panel count per input edge. The input N=0 delegates density to GHOST. Stronger relative linear refinement was requested than the realized panel counts indicate, especially 28→32. The production estimated published error uses the realized ratio, δ/(r−1) for assumed order one. The estimate flagged all these cases. The 4.2 GHz case also shows that realized r approaching 1.5 supplies no guarantee at a strict target. It had a ratio of 1.447. Its TE discrepancy exceeded target by 1.76e−5, over five times the greatest observed TE reference spread of 3.18e−6. Adjacent N=32 and N=34 failed the strict native policy. N=32 would have passed the separate RMS/max-only experiment, but the six-limit policy rejected it on phase. The 3.5 GHz TE overshoot was 1.18e−4 with reference sensitivity around a few parts per million.

Distinct fresh calls directly to the public entry point reproduced the witness fields bit-for-bit without observation hooks. Measured comparisons used both channel peaks and GHOST’s true six-limit evaluator, including its dB and phase floors. The uninstrumented wall times, actual RSS, native estimate and certification state are in each witness's `plain.json`. Earlier instrumentation only observed intermediate public P1 solves and gates. Several short wall times were recorded while other CPU-intensive studies shared the host. They do not establish backend throughput.

The 2.55 GHz control scales the four original physical vertices to one third of their length and increases frequency threefold. Its geometry is 36.7 mm long and all edges use ordinary N=0. It reproduced the 0.85 GHz field errors and mesh decisions, with TE sensitivity to the P3 and P2 reference choice below 3.43e−7. These two runs are electrically equivalent. They establish reproducibility inside the usual 2–15 GHz range, and count as a scale check, not two independent failure mechanisms.

### Prospective precise-policy choices

At 1.5 GHz N=2, P1→P2 failed the complex RMS and maximum checks. At 3.5 GHz N=6 and 4.2 GHz N=33 every P1→P2 check passed in both polarizations while P1 remained outside target. Both fields can still carry the same signed discretization error. At 1.5 GHz N=2 the full P2→P3 comparison passed, and the actual P3 error fell to 1.94e−4 TE and 1.26e−4 TM. At 4.2 GHz N=33 it also passed, with actual P3 error 1.49e−5 / 8.64e−6. Upgrading polynomial order materially changed the error in these cases. We recommend using a failed P1 published-error screen to trigger independent refinement (or refuse at the resource limit), then returning the verified higher-order field. Keep convergence, conditioning and quadrature controls. A single P2 difference at the requested tolerance cannot certify P1. The reported δ/(r−1) assumes a leading first-order term; it cannot generally exclude shared error across meshes or provide a validated universal bound.

In the full-six-limit group, 80 jobs produced 49 refusals and 31 accepted results, five of which exceeded target (four distinct unscaled configurations). Each received its fresh high-order check. Gating the existing estimated-error diagnostic would have detected all five and would also have declined 13 of the 26 within-target outputs. Using the full six-limit P1–P2 comparison as a veto on published P1 would have detected only one of five. The separate P2 fields of all 31 accepted jobs were inside the stated targets. These are deliberately selected low-order cases and a repeated scale control. A P2 promotion can be investigated without committing the present policy to a fixed lower-order output. The combined studies should evaluate how such a policy treats rejected jobs and cases beyond PEC kites.

## Reproduction and evidence

From this directory, set MAIN to the shipping 0ebf027 checkout. FIXED is a separate disposable copy with the previous audit's `p1/candidate.patch` applied. The Linux scripts pin CPU 0 and constrain BLAS and assembly to one thread. Use a fresh copy to rerun timings because early drivers skip a label if a host record exists. The main numerical inputs, raw arrays, separate per-order references and native mesh evidence are archived here. `suite.py` and `extended.py` record timeouts. `run.py` records elapsed time, whole-process high-water RSS and native numerical diagnostic records per completed call. `plain.json` records the public solve without study instrumentation or the P2/P3 follow-up. Native Linux libraries were used. Windows and a physical 32 GB desktop were untested.

```sh
python suite.py "$MAIN" "$FIXED" initial
python suite.py "$MAIN" "$FIXED" extra
python suite.py "$MAIN" "$FIXED" refs
python extended.py "$MAIN"
bash priority.sh "$MAIN"
bash six.sh "$MAIN"
bash freq.sh "$MAIN"
bash low_n.sh "$MAIN"
bash small.sh "$MAIN"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
taskset -c 0 python run.py "$MAIN" kite 33 0.0001 kite-n33-0.0001-main-six --six-limits --confirm-p3
taskset -c 0 python run.py "$MAIN" kite 2 0.001 fs-1.5-n2 --frequency 1.5 --six-limits --confirm-p3
bash extra_refs.sh "$MAIN"
python analyze.py
python six_compare.py "$MAIN"
```

The raw kite references under `references/` and their generating inputs come from `audits/codex-2026-11-30/corner-grading/rule/` at `f46096f`. Its `REPORT.md` and `study.py` reproduce the independently refined prior reference and provide the separate analytic wedge-rate checks. The current frequency sweep and all native Automatic results are new. The newly generated references preserve per-run records and arrays under `results/fs-*-ref*/`. The per-channel six-metric comparisons are in `enrichment_gates.json`. The wider spectrum and reduced N=0 proportional control were follow-ups to the initial result. These fixture counts are selected experiments and cannot estimate the frequency of failure on user models.
