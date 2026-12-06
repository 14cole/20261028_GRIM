# Physical check of quadratic and cubic convergence in Automatic

Subject `414bb11`, with unmodified numerical algorithms and full certification. The decision to try four hosted fixtures is recorded in `PLAN.md` at `ad4cee1`. The local strip and 15 GHz channel were extra tests. Wall time and whole-process-tree RSS come from an external monitor; time includes the interpreter start. Each run used a fresh process, both polarizations, 180 monostatic angles and a 13 GiB grant.

From the repository root, reproduce a hosted case with the pinned NumPy and SciPy versions in the workflow. For example:

    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python audits/codex-2026-12-06/degree-direction/run.py taper 23 347

For the 15 GHz asymmetric channel, set `D=audits/codex-2026-12-06/degree-direction` and run from the repository root:

    mkdir -p output
    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python "$D/measure.py" output/channel python "$D/observe_refine.py" "$D/cert.py" . "$D/results/channel15/case.geo" 15 output/channel --budget 13

The local 302 GHz strip used the same `measure.py` and `cert.py` entry points, with no inner observer. The geometry is in `results/local_strip12/case.geo`. The raw products save the complex fields in both channels. Endpoint hashes from the observed runs serialize each panel's endpoints and primitive identity so that polynomial degree does not affect the hash.

## Ordering result on the five new elongated conductors

All five certified in Automatic. In each, Compressed failed on the quadratic mesh, Dense recovered it, and Compressed failed again on the cubic mesh with the same panels. Each hosted trace records the explicit condition-probe exception and the panel endpoint digest.

| Fixture | Frequency (GHz) | Panels on initial mesh | Complete stock job (s) | Peak GiB | Time in failed first cubic Compressed attempt (s) |
|---|---:|---:|---:|---:|---:|
| Strip 12°, local | 302 | 3,840 | 252 | 7.25 | no channel timer |
| Strip −18° | 345 | 4,380 | 335 | 9.44 | 55.1 |
| Strip 21° | 330 | 4,192 | 633 | 8.77 | 42.0 |
| Tapered hexagon 23° | 347 | 4,170 | 218 | 8.71 | 46.9 |
| Tapered hexagon 50° | 309 | 3,714 | 275 | 7.10 | 56.4 |

The 21° strip required one further cubic mesh. The charged time column identifies work spent in the first failed cubic call. No end-to-end candidate speedup was measured on these five. The positive sample covers elongated conductors, with one frequency per placement. It does not establish a universal relationship between a quadratic and cubic solve.

## A correct solve the suggested 1e-4 early exit would abandon

On the 5.65 m asymmetric reentrant PEC channel at 15 GHz, a 4,228-panel cubic TE solve (12,684 unknowns) exceeded 1e-4 *after its first correction* on both Linux machines. During the original certified Automatic run, the first two physical backward errors were 1.1134e-3 and 1.13998e-4. The condition probe eventually reached 6.13e-17, and the TE channel completed. The subsequent TM adjoint condition probe stalled and the public controller continued with Dense. The quadratic Compressed mesh had served both channels.

A second machine ran Compressed and funded direct Dense separately on the exact same 4,228-panel cubic TE mesh and independently solved all 180 monostatic angles. The endpoint and primitive digest for both and the first host is `d72eb46d84be9c797cca6e55f96f480cd6d13a6dc9971c06d45c1ca4c49e6749`.

| Fixed TE, 15 GHz | Compressed | Dense |
|---|---:|---:|
| Condition estimate | 226330.563030 | 226330.563033 |
| Maximum residual reported | 1.41e-13 | 1.76e-15 |
| Time, seconds | 101.3 | 94.2 |
| Peak tree RSS, GiB | 1.61 | 5.31 |
| Quality gate | passed | passed |

On the second host the first Compressed error was 1.513e-3, after its first correction 2.224e-4, and its last reading was 1.159e-16. The maximum complex difference from Dense over all 180 angles, divided by the Dense peak, was 4.687e-13. This directly falsifies a proposed early rejection based on either of the first two values. It demonstrates accuracy against the same discretized matrix; independent discretization accuracy and mesh certification are separate tests. Measurements are single runs per mode with NumPy 2.4.6 and SciPy 1.17.1 on the hosted runner; the local run used NumPy 2.3.5 and SciPy 1.17.0.

To reproduce from the repository root, with `D=audits/codex-2026-12-06/degree-direction`:

    mkdir -p output
    for mode in compressed dense; do
      OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python "$D/measure.py" "output/$mode" python "$D/observe_refine.py" "$D/fixed_channel.py" . "$D/results/channel15/case.geo" 15 "output/$mode" --budget 13 --mode "$mode"
    done

The per-mode arrays, probe traces, metadata and external RSS are in `results/channel15_fixed`. The physical backward error recorded by the observer is a lower bound on the maximum of the physical and dimensionless errors used by the full hierarchical solver. The successful channel checked both.

## Complete job on the same channel at 14.8 GHz

The full request certified at 5,854 cubic panels (17,562 unknowns), with complex mesh change 6.10e-5 and 0.00706 dB. The 180 final fields per channel were bit-identical between Automatic and forced Dense. Automatic took 716.5 s and 9.16 GiB; forced Dense took 418.8 s and 10.07 GiB. On the original 4,170 panels Compressed solved TE but stalled in the TM condition probe at both P2 and P3; after refinement the Compressed P3 TE probe stalled. All three steps completed through Dense. These are complete fresh jobs, one timing per mode.

The original cubic TE channel reached a physical adjoint-probe error of 1.945e-3 before correction, 6.860e-4 after one correction and 2.172e-16 at convergence. Its 180 Compressed fields agreed with independently forced Dense on the identical mesh to 3.898e-13 of the peak. TE passed on the same mesh on which TM stalled. See `results/channel148` for traces, per-degree fields and the final fields.

An additional full 15 GHz *forced Dense* reference on hosted Linux ended before it wrote a solver result. The measured command exited 245 after 26 min 45 s. The Linux measurement wrapper returns its child process status directly; the code is consistent with the child ending on signal 11 (SIGSEGV). There is no native backtrace or failing phase, so the cause is unresolved. No full-job reference can be inferred from this run. The direct fixed-mesh reference above finished independently. The terminal record is in `results/channel15_ref/terminal.log`, from Actions run 47632861040, job 146029163244.

## Complete 15 GHz Automatic outcome

At 15 GHz, the original certified Automatic job ended with a numerical refusal after 3,605.99 seconds (60.1 minutes), with a 9.55 GiB peak under the 13 GiB grant. It published no final field. On the 11,862-panel/35,586-unknown cubic mesh Compressed stalled in the TE condition probe. The final same-mesh Dense estimate was 20.61 GiB against 12.17 GiB remaining. On an earlier 5,933-panel cubic mesh Dense TM estimated a condition of 1.43439e6, above the 1e6 limit. The first quadratic and cubic meshes on the alternative, 5,826-panel family both stalled in Compressed TE and completed through Dense. Thus this family provides an additional same-panel P2/P3 observation.

The public request tried the identical 5,933-panel Compressed TE mesh twice and the identical 35,586-unknown Compressed TE system twice. The final Compressed attempts took about 400 and 393 seconds. The channel timeline includes equal endpoint and primitive digests and the exact refusal texts. The large cost of a request-level retry on this case is a separate opportunity for review. It is not an end-to-end performance estimate for changing its routing.

See `results/channel15/automatic.json`, `automatic.events.jsonl`, `automatic.external.json`, `automatic.rss.csv.gz` and `timeline.json`. Each call used the original product numerical code. The harness catches and records solver exceptions, so the terminal result is the `raised` outcome in its JSON. No angles from the unsuccessful request are counted as certified or published.
