"""Render this study's changing run counts after all planned attempts complete."""
from collections import Counter
from statistics import median
from common import *
from score import compute
s=compute();rows=s['rows'];assert len(rows)==60,'All 48 ordinary flagged, 8 supplementary and 4 stock controls must be complete.'
normal=[x for x in rows if not x['graded'] and not x['baseline']]; extra=[x for x in rows if x['graded']]; ctrl=[x for x in rows if x['baseline']]
assert (len(normal),len(extra),len(ctrl))==(48,8,4)
def nm(q):return sum(1 for x in q if x['status']=='published')
def routes(q):return '|'.join(sorted(set(str(x['route']) for x in q)))
def frac(q):return max((max(x['error'].values())/x['target'] for x in q if x.get('error')),default=0.)
def total(q):
    pub=[x for x in q if x['status']=='published']; assert all('error' in x and 'classification' in x for x in pub)
    worst=f"{frac(q):.3f}" if pub else "—"
    return f"{len(q)} | {len(pub)} | {len(q)-len(pub)} | {sum(x['classification']=='wrong' for x in pub)} | {sum(x['classification']=='inside' for x in pub)} | {worst}"
def e(q):return '/'.join('%.3g'%q[p] for p in ('TE','TM'))
print('''# Small-job precision around coated-body interior resonances

We tested the public research controller at exact analytically known representation resonances on a new asymmetric coated body. The PEC core is a 32 × 19 mm rectangle tilted −7° and centered at (4, −3.4) mm. Its 67 × 41 mm outer contour is tilted +14° and centered at (3, −2) mm. The lossless shell has relative permittivity 2.6 and relative permeability 1.12. Both curves have exactly four edges, eliminating the ambiguity between a CAD polygon and a smooth circle. The exact core (1,1) mode uses `c/2 * hypot(1/0.032,1/0.019) / sqrt(2.6*1.12)`. We tested it at 5.3767064903 GHz and 0.9975/1.0025 frequency multipliers. A separate (7,1) eigenmode of the exterior continuation inside the rotated rectangular outer contour occurs at 16.0818853025 GHz. The long side spans 3.594 free-space wavelengths there. These are interior singularities of a boundary representation. Physical scattering fields need not have sharp peaks at these frequencies.

## Reference qualification

We used 180 equally spaced monostatic angles and retained raw complex TE and TM. References were generated independently of the Automatic P2/P3 pair. One code solves physical trace integral equations by Legendre–Gauss Nyström collocation with separate Green-identity constraints, pivoted column-scaled QR, and random-sequence fitted and held-out interior points. The other is shipping GHOST performing independently specified, corner-resolved continuous P3 Galerkin solves. Each has two discretizations of the exact same boundary; the probe sets and degrees or resolutions change between Nyström levels. The metric is the maximum absolute angular complex discrepancy divided by each channel's peak amplitude. The primary is the finest Nyström field. The uncertainty below is the *largest* pairwise difference among the four references, normalized to that same peak. It is an empirical check of discretization and method dependence. All eight per-channel uncertainties are below `2e-5`, the requested allowance at the stricter `1e-4` target.

| Mode | Frequency GHz | TE / TM empirical uncertainty | TE / TM finest Nyström vs finest GHOST |
|---|---:|---:|---:|''')
for c in FREQ:
 z=s['references'][c];k=max([k for k in z['differences'] if '-gal-' in k], key=lambda k:int(k.split('-m')[1].split('-')[0])); print(f"| {c} | {FREQ[c]:.9f} | {e(z['uncertainty'])} | {e(z['differences'][k])} |")
print('''
The rotation is represented by IEEE doubles. The resulting geometric perturbation is at coordinate-rounding scale. At the high mode an initial 14-interval GHOST reference violated the gross four-panels-per-material-wavelength floor. Its rejection is archived. We generated qualifying 32- and 46-interval graded P3 reference inputs instead. No failed production reference was used to score the controller.

## Complete Automatic jobs

The ordinary inputs use their eight original primitives, six different count choices and both full six-limit policies. Negative count requests mean points per material wavelength and `N=0` selects shipping density. Positive counts specify each input edge. Runs are separate processes, 180 angles and both polarizations, pinned to one CPU with one numerical thread. `class=inside` requires the actual field plus the measured reference uncertainty to be within target on *both* polarizations. `wrong` requires exceeding the target by more than that uncertainty. The last column below is true discrepancy versus primary, divided by target, over returned fields. Ordinary larger inputs can dispatch to the existing hp search. Native metadata or the saved production refusal stack identifies the submitted P2/P3 route.

| Case | Attempts | Published | Refused | Wrong | Inside including uncertainty | Worst normalized target fraction |
|---|---:|---:|---:|---:|---:|---:|''')
for c in FREQ:
 for t in [1e-3,1e-4]:
    group=[x for x in normal if x['case']==c and x['target']==t]; print(f'| {c} {t:g} | {total(group)} |')
for name,q in [('Ordinary small P2/P3 route', [x for x in normal if x['route']=='submitted_p2_p3']),('Ordinary other dispatch', [x for x in normal if x['route']!='submitted_p2_p3']),('Explicit corner-graded supplementary jobs',extra)]: print(f'| {name} | {total(q)} |')
print('''
The grade intervention is a separate submitted geometry encoding with the same physical boundary. It supplies explicit end-layer cuts before the solve; the research controller performs no internal h retry. On the exact core mode the ungraded 12 PPW job at `1e-3` met the target with true TE `4.02e-4`. At `1e-4` the ordinary input choices commonly refused. Fourteen interior intervals with three dyadic end layers at every real corner succeeded even when all six limits were multiplied by 0.8, giving true TE / TM `2.07e-5 / 8.35e-6`. On the more electrically extended outer-mode case, 12 PPW used the new submitted-P2/P3 path at `1e-3` and returned true TE/TM `3.30e-4 / 2.69e-4`. At 20 PPW or default density the existing larger hp search took over. Deepening the submitted graded mesh from 30 to 40 interior intervals also served the high-mode `1e-4` target. The comparison does not establish a universal layer count or a general upper field-error bound.

## Matched stock and research costs

The recorded times run from the start of each fresh Python worker, including imports, through the public solver and field serialization; OS high-water RSS includes the complete worker. Different repetition series shared the pinned CPU for part of the suite. These single-run wall times document job cost and are insufficient to establish speedups. Four ordinary input/control pairs were repeated with the shipping controller. A rejected job is charged in full.

| Job | Stock result | Wall s / MiB | Flagged result | Wall s / MiB |
|---|---|---:|---|---:|''')
for x in ctrl:
 y=next(a for a in normal if a['case']==x['case'] and a['n']==x['n'] and a['target']==x['target']); print(f"| {x['case']} N={x['n']}, {x['target']:g} | {x['status']} | {x['process_wall_s']:.2f} / {x['peak_mib']:.1f} | {y['status']} | {y['process_wall_s']:.2f} / {y['peak_mib']:.1f} |")
print('''
**Decision.** Retain the experimental route for further qualification. These actual exact-mode and detuned tests support the returned subset across this case family. Strict-policy yield depends on submitted resolution. Keep a distinct refusal outcome and continue charging it. Windows and a physical 32 GB desktop were untested.

## Reproduction

`BASE` is a clean checkout of `0ebf027` and `CAND` is a checkout containing the opt-in controller from this branch. Export the original Linux Python environment, choose an allowed `CPU` index, and run from this study directory. The first two commands recompute Nyström and native high-order Galerkin references. `references.log` includes the earlier coarse high-mode refusal; `reference_failure.py` reproduces it explicitly. `PLAN.md` and `FOLLOWUP.md` document the primary choices and later additional controls. `vendor/boundary.py` is copied from `2508753`, `nystrom/coated.py`, and `vendor/green.py` extracts the interior-point, off-surface layer and pivoted QR routines from the same earlier independent audit. These algorithms are included so that every oracle can be rerun from this folder.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash refs.sh "$BASE"
bash outerrefs.sh "$BASE"
python reference_failure.py "$BASE"
bash trials.sh "$CAND"
bash controls.sh "$CAND" "$BASE"
python score.py > summary.json
python report.py > REPORT.md
```
''')
