# Independent GHOST review

Synthetic inputs only. The repository on this branch is the bench. It has an independent Git history. Do not merge this branch into the application.

## Reproduce on Linux

Use sibling directories grim, venv, home, bench. From a fresh parent directory, with Python 3.11 available, run the following commands. At review time the source checkout was sparse through the blind phase. These commands set up a reproduction after unblinding.

```sh
git init -q grim
git -C grim fetch --depth 1 https://github.com/14cole/20261028_GRIM.git c01fce4956cd1e054f7c2d7628c564fad48a9765
git -C grim checkout -q --detach FETCH_HEAD
git clone --single-branch --branch codex/ghost-review-2026-12-29 https://github.com/14cole/20261028_GRIM.git bench
python3.11 -m venv venv
venv/bin/pip install -r grim/requirements.txt triangle==20250106
mkdir home
cd bench
. ./env.sh
python audit.py
```

Run scripts from bench. Replays overwrite matching evidence in your copy. The archived JSON uses gzip and may include nonfinite diagnostic sentinels understood by Python. Paths to the working directory are replaced with a dot. Read with blind.read(tag). Timing on this Linux machine varies. For each finding the first command below is the short reproduction.

| Command | What to look for |
| --- | --- |
| python ogive.py | True certificate with both co-polarized fields outside the independent enclosure. See BOUND.md, bound.txt and ogive.txt. |
| python certificate.py | Another false certificate, flat-ended cylinder. |
| python datasets.py rename | Destructive copy in an isolated temporary directory, plus two clean controls. |
| python window.py saveas extra | Save a different drawing at the original path. Export before the new solve. Compare with python window.py control. Uses an isolated INI and disposable output. |
| python sheetcase.py | Compare the 99-panel sheet with the real thickness, more panels, fewer panels and the checked solver. |
| python strip.py | Nearby 0.5000 mm case. Default low-level solve vs condition-checked survey. |
| python lost.py | Worker exits after publication. The parent's failed replacement invalidates one verified recovery entry. Uses only its own temporary files. |
| python diagnostics.py | Bistatic count and the refusal for TYPE 3 plus TYPE 5. |

## Evidence trail

- PLAN.md was committed at 9bed9f6737d782805049f42d7795c9cc9cd97777. The next two commits establish reference.py, measurements.py, differential.py and controls. The blind evidence commit is 5f7ab33b0678855bdd9c25859a6115bb99a946e9. No prior GHOST references were used. The input cheat sheet itself includes the authors' performance and accuracy claims. The implementation, previous tests, studies and board were opened only after this commit. Additional post-blind cases are identified below.
- Python 3.11.18, pinned Linux dependencies and triangle 20250106. Four CPU quota, 16 GiB. The source package path printed at import was the sibling grim/tools/GHOST/ghost_backend. The review used isolated settings. No Windows system was available.
- reference.py implements volume P1 FEM on constrained triangles with separate sheet traces and the outgoing Hankel logarithmic derivative for angular orders −21 to 21. Higher orders use a local Robin closure. finalcheck.txt is the control, controls.txt and check.txt are earlier partial pilots. The latter were stopped during slow factorization. For the 2-D far wave with the radial phase removed and magnitude equal to the square root of scattering width, multiply by −sqrt(2k)(1+i) to obtain stored B. This constant was fixed on the PEC series control for both HH (TM) and VV (TE). Ordering is incident angle first in GHOST. Reference arrays have receiver rows and incident columns. A co-polarized sample is one complex value.
- Rebuild independent arrays with python measurements.py, python differential.py and python refine.py. Results in volume/ include three base grid sizes and tip grading for sheets. Thin compares the midsurface with a rectangular dielectric of the specified thickness. Empty-domain residual was important for this small field. differential.py subtracts it using identical meshes. GHOST's field is unchanged. No thresholds changed.
- blind.py, compare.py, certify.py, challenge.py, inputs.py, laws.py, bash mutate.sh. The last command appends a 0.02 rad phase rotation in a disposable copy. A relative translation check cannot see this fault. Both absolute comparisons can. Sampled responses and refusals are in raw/. Recreate the extra PEC control with blind.run('control'+fn.__name__, blind.geo([blind.pec(blind.circle(180))],1),fn) for fn in (blind.mono,blind.bi). The data files beside scripts are synthetic. inputs.py creates malformed ones deliberately.
- roundbody.py, extraround.py, shell.py, dipoles.py, metrics.py. The first variation integrates the volume of the actual piecewise linear profile. dipoles.py was added as a second reference after seeing initial large discrepancies and before unblinding. It solves the full Cartesian 3-D dyadic dipole interactions on occupied voxels by iteration, using zero-padded FFT convolutions and a radiating polarizability. Compare the sphere to the independent Mie series. Grid occupancy errors need not decrease monotonically. The exact contrast bound is stronger evidence than extrapolating that sequence.
- After unblinding, selection.py searched 0 to 90 degrees by 1 degree for close base and fine predictions with a large discrepancy, then reran selected single angles through the real certification entry point. This is counterexample selection, not a prevalence estimate. ogive.py extended and certificate.py extended repeat in inches, refine the 3-D volume solution and increase the GHOST density. These extended sequences can take several minutes. BOUND.md gives a separate derivation. 3-D numbers use f with 4π|f|² in square meters. BoR input angle is aspect from the axis.
- more2d.py forces Compressed on small meshes. attack.py and weakfault.py patch only this Python process. Short and long range matrix products include the same fixed coefficient perturbation in forward and transposed applications. The perturbation is a fraction of the chosen diagonal. The block case instead changes a stored near block after sealing. Seed 123 makes integrity.compare repeatable. LEAF=24 and minimum unknowns 1 exercise small systems. Check raw/stats_probe* for coefficient checks, and raw/probe* for fallback warnings and returned fields. A successful call may have switched away from the FMM. In particular, the far-offset metal control did. These tests characterize samples and do not establish a worst-case bound. summarize.py gives selected peak and local errors. edge.py, thincheck.py and refine_strip.py are exploratory scans. The thickness scaling in refine_strip.py only locates candidates. sheetcase.py uses the actual thickness in the independent FEM.
- datasets.py exercises joins, subtraction, conversion, renaming, geometry and portable bundle validation. conversion.py resolves the apparent CSV discrepancy in datasets.txt by reading storage_domain. Native raw B and physical amplitude differ by 2 sqrt(k). interruption.py, retry.py and lost.py exercise real Linux processes and fault injection at file boundaries. ENOSPC was simulated. The volume was never filled. window.py launches the integrated GrimCutWindow offscreen and supplies dialog choices. The appended half-outline and cancel checks run with extra. firstwindow.txt logs an earlier edit-only check.
- benchmark.py tries subtracting the empty object's numerical return. It can make the result worse. guard.py tests a warning without changing fields. sweepbench.py compares preparation scopes. Times include other machine activity and do not establish general speedups.

Most numerical drivers have matching text logs. The initial comparisons are in comparisons.txt, cert.txt, laws.txt and metrics.txt. The final issue report distinguishes verified failures from proposals and scope limits.
