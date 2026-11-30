# Experimental small-job controller

**The public controller was implemented and exercised. The independent 4.4 GHz gap test triggered the stop condition for a field-accuracy claim, including with the 0.8 change multiplier. Retain this branch for reproduction.** The numerical decision in the shipping profiles is unchanged. The independent gap study gives the geometry, both-code references and failure.

## Entry and scope

On the research checkout:

```python
from ghost_backend.execution.options import efficient_defaults
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified

target = 1e-4
policy = dict(complex_max_limit=target, complex_rms_limit=target/2,
              rms_limit_db=20*target, max_abs_limit_db=100*target,
              phase_rms_limit_deg=200*target, phase_max_limit_deg=1000*target)
result = solve_monostatic_rcs_2d_certified(
    geometry_snapshot=snapshot, frequencies_ghz=[4.2],
    elevations_deg=list(range(0,360,2)), geometry_units="meters",
    mesh_convergence_policy=policy,
    execution_options=dict(efficient_defaults(), research_small_job_p3=True),
)
```

The research flag enables the new small-job dispatch only. All limits, including any experimental margin, are supplied by the caller. The preceding example gives the unscaled six-limit policy. A candidate study must record exactly which gates it scales. The option is absent from existing defaults and the GUI. It accepts actual booleans. Enabling it requires certified, double-precision 2-D monostatic Automatic meshing. The dual-channel entry, the explicit single-polarization entry, Dense and Compressed, and a frequency sweep are supported. One-shot, bistatic, single precision and BOR calls cannot select it.

The `twod/adaptive_geometry.py` decision retains the existing physical-material exclusions. With the flag enabled it selects `submitted_p2_p3` when the largest predicted linear reference mesh across the frequencies under consideration falls below the ordinary 512-panel threshold. This includes explicit fixed-count inputs in range. These counts are estimated reference panels, distinct from the realized count and from unknown count. Native larger hp jobs retain the existing hp controller. An unsupported P1-only material or optimizer path, or exhaustion of larger hp trials, refuses when the opt-in caller would otherwise publish a linear fallback. The desktop forecast and HPC scheduler price the P2/P3 unknown counts on the uncoarsened panels. Worker reservation and backend admission remain active.

`twod/adaptivity.py` attaches the small route to the public certified dispatcher. It runs global P2 and global P3 on the submitted snapshot, preserving native wavelength sizing and corner treatment, requests condition estimates and strict algebraic checks, and calls the shipping surface-wave and integration qualification. The native comparator checks both channels against all six limits. Its output contains the P3 arrays, per-channel degree and panel evidence, and the ordinary certified result metadata. The budget is two polynomial orders on one submitted mesh. A failed comparison, condition or integration qualification raises the native exception and yields no fields. Admitted alternate linear-algebra backends can retry backend numerical failures. The research controller has no adaptive h-retry or P1 publication after a failed comparison.

## Complete-job timing and regression controls

The four-edge 35-degree PEC kite at 4.2 GHz requested N=33 per edge, 180 distinct angles and both polarizations. It is the previously studied plumbing control. The field metric is maximum angular complex discrepancy divided by the reference peak per polarization. The packaged references are the prior graded P3 and separate uniform-input P3 controls from `1ecee22` (`p1-study/references/`). They differ by `6.49e-7` TE and `2.22e-7` TM. The gap study provides the new independent, two-code falsification test.

| Three fresh jobs per case | Whole-process wall median and range (s) | Peak RSS median (MiB) | TE / TM discrepancy at target 1e−4 |
|---|---:|---:|---:|
| Main, public Automatic P1 pair | 6.78 (6.68–8.48) | 98.8 | 1.176e−4 / 5.176e−5 |
| Research checkout with flag omitted | 6.62 (6.55–10.31) | 98.8 | bit-identical to main |
| Opt-in submitted P2/P3, publish P3 | 7.56 (7.40–12.29) | 113.2 | 2.401e−5 / 1.418e−5 |

Each timer includes starting Python, solver execution, field and metadata export and process exit. Peak RSS includes imports and both solves. Research fields were bit-identical to a separately dispatched P3 specified solve. P2 and P3 used the same 152 realized panels; the ordinary P1 pair finished at 220. On this fixture opted-in median wall was 1.116× main and median peak RSS 1.146× main. Wall ranges overlap amid substantial shared-host load. Raw cost accompanies each numerical outcome. The deliberately ultra-tight target (`1e-9`) cost 16.16 s / 113.3 MiB; a forced condition rejection at P2 cost 11.58 s / 102.3 MiB. These negative controls are not estimates of typical user-job times.

Six verification tests cover optional typing and mode checks, fixed-count and large-mesh eligibility, HPC forecast versus desktop degree and DOFs, active numerical gates, flag-off field identity, direct P3 field identity and two-frequency publication. Separate calls exercised forced Compressed, single TE and multi-frequency dual-channel exports. Each frequency retained 180 angles and two-phase evidence. A condition threshold of 1.5 refused P2 at an estimate of 152.781, and the full-field gate refused the ultra-tight target.

## Reproduce

Set `MAIN` to a clean production checkout at `0ebf02758a37f65237cc5fbadea7dda5f31b1892` and `CANDIDATE` to the public controller research branch. Use the shipping requirements and prebuilt Linux libraries. From an unpacked copy of this directory:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python exercise.py "$MAIN" "$CANDIDATE" --cpu 3
PYTHONPATH="$CANDIDATE/tools/GHOST" python -m unittest -v test_controller
python score.py > replay-summary.json
```

`exercise.py` invokes the public entry without monkeypatching, saves literal geometry, complete metadata and complex amplitudes when available, and times every attempt from a new process. One launch repeated with `--only multi` to preserve the physical angle/frequency axis in the output, and one repeated with `--only bistatic` after finalizing the non-monostatic validation message. The final physical decisions agree with the initial runs. `summary.json` is derived from the final records. `runs/first_research/` is an earlier geometry encoding with the ordinary 20 PPW and only an inner timer. Windows and a physical 32 GB desktop remain untested.
