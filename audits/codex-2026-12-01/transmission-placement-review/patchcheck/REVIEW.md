# Applied-source verification and a counterexample outside the selector

**The supplied patch fixes Claude's 5-PPW `held` failure. Its coordinate-selection rule needs further work before product promotion.** A nearby, valid panel pair still refuses after 24 levels on both main and the patched source. Changing only the coordinate representation for that pair restores agreement with independent quadrature. This is a reproducible limitation of the proposed fix.

## Independent replay of the archived arrays

Applied `guard/compensated-frame.patch` to a separate export of main `394f782`. The 5-PPW, 8-layer, 3 GHz, fixed-P3 held solve ran the actual imported source. The driver used its ordinary `stock` route without injecting a replacement function. The TE and TM arrays and all 180 angle values match both the guard study's instrumented candidate and its separately applied-source solve **bit for bit**. The public linear-system quality gate passed, with 511 panels, 2,374 unknowns and maximum residual 5.95e−13. This CPU-0 run took 5.43 seconds from entry to field generation and 412.0 MiB peak process RSS. The guard study's CPU-1 applied-source run took 10.38 s and 411.8 MiB. Shared-host wall times vary. Relative to Claude's fine independent formulation the maxima were 8.60e−8 TE and 1.05e−6 TM. The fixed solve does not perform Automatic mesh certification. [Original pair, references and full runs](../guard/REVIEW.md)

I regenerated all eight complex banks in `results/frames.npz` using a clean copy of check.py, the final applied source and the release Python environment. Every bank was bit-identical to its archive. I also recalculated all 96 ratios from the arrays. The test combines six geometric configurations, forward/reversed parameterization, source/observer normal choices and two wavenumbers (real, and complex lossy) for 48 cubic panel pairs and two kernels each. It sends these cases directly to the low-level quadrature as a mixed batch. Their eligibility for automatic dispatch varies.

For each pair and each kernel I compared the Frobenius difference to `1e-9 * max(norm(reference), float64 epsilon)`. This whole-block diagnostic uses the same nominal target and floor as the local estimator, but evaluates the error against the actual independent integral. The maximum allowance fraction was **8.28e−6 for S and 0.757893 for K**. The reference spread between quadrature orders 128 and 256 was at most 2.25e−6 and 2.94e−5 of the corresponding allowances. Thus all 48 returned blocks passed, but the K result in the reversed 219° configuration used 76% of the allowance. [Cross-check driver](check.py)

## A remaining refusal on a valid translated pair

I repeated the worst configuration (`3-1`) with the fixture's origin moved from (2, −2/3) m to (3, −1) m. The same 1 mm source edge and 0.6 mm observation edge are separated axially by 42 µm. The transverse displacement is roughly 7–9 nanometres. Both panels are reversed, and the tested derivative uses the observer normal. The lossy wavenumber is 126.2−4.2i m⁻¹. This pair meets the shipping thin-gap dispatch geometry criteria. Coordinates were regenerated as binary64 at each location and the independent reference uses each location's own stored floats, including any differences from rounding.

At the original offset the physical K error was 0.757893 of the allowance. **At the 3 m offset, both main and the patch refuse at depth 24 with estimated error 1.951e−9.** The normal-height selector uses inner-panel length as its scale. This case lies just outside the selector's threshold, and evaluating the world coordinate still loses significant digits before the inner-origin subtraction. The applied-source run took 7.64 s and 557 MiB for the bounded test process, including independent reference evaluation. The result is a refused block. We did not run a complete geometry or far field for this additional control.

For an intervention on this single pair I forced the already implemented accurate frame by changing only its selection threshold. The integration target and physical kernels were unchanged. It returned within depth five. Relative to the independent 256 × 256 physical integral, S used 7.34e−6 and K used **1.77e−4 of the allowance**. The corresponding 128/256 reference spreads were 2.05e−6 and 2.93e−5. The representation removes the refusal on this case. This diagnostic does not establish a suitable universal selection threshold. Review world-coordinate conditioning and test more translations before promoting the patch. Preserve the independent genuinely underresolved rejection controls in the guard study.

## Reproduction

Set MAIN to a clean main export at `394f782`, SURVEY to Claude's survey-rebuttal directory at `8a05f68` with its sibling dependencies, and AUDIT to a writable extraction of this Codex audit. Set PYTHON to the release Python interpreter with NumPy, SciPy, mpmath and the ordinary GHOST dependencies. Use an available CPU. For a fresh replay, running check.py from the copied directory below preserves the archived complex banks.

```sh
export MAIN SURVEY AUDIT PYTHON
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
work=$(mktemp -d)
mkdir -p "$work/source" "$work/patchcheck/results"
cp -a "$MAIN/tools" "$work/source/"
git -C "$work/source" -c core.whitespace=cr-at-eol apply "$AUDIT/guard/compensated-frame.patch"
cp "$AUDIT/patchcheck/check.py" "$work/patchcheck/"
ln -s "$AUDIT/guard" "$work/guard"
GRIM_ROOT="$work/source" taskset -c 0 "$PYTHON" "$work/patchcheck/check.py"
GRIM_ROOT="$work/source" taskset -c 0 "$PYTHON" "$AUDIT/guard/job.py" stock 5 8 "$work/applied-source"
"$PYTHON" - "$work" "$AUDIT" <<'PY'
import sys
from pathlib import Path
import numpy as np
work,audit=map(Path,sys.argv[1:])
for first,second in [(work/'patchcheck/results/frames.npz',audit/'patchcheck/results/frames.npz'),
                     (work/'applied-source.npz',audit/'guard/results/compensated-5-8.npz')]:
    with np.load(first) as a,np.load(second) as b:
        assert set(a.files)==set(b.files) and all(np.array_equal(a[k],b[k]) for k in a.files)
PY
```

To reproduce the additional refusal and the representation-only intervention, run this script in the same shell. Each route uses the same literal construction. The final route changes only the numeric selector on the applied source.

```sh
for mode in main patch force-frame; do
    export ROUTE="$mode" GRIM_ROOT="$work/source"
    if [ "$mode" = main ]; then export GRIM_ROOT="$MAIN"; fi
    taskset -c 0 "$PYTHON" - <<'PY'
import os,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(os.environ['AUDIT'])/'guard'))
from blocks import make_z, full_reference
from ghost_backend.twod.assembly import thin_gap as tg
v=.001*np.array([np.cos(np.deg2rad(219.)),np.sin(np.deg2rad(219.))])
n=np.array([-v[1],v[0]]); o=np.array([3.,-1.]); dx=.042; h=7e-6
x=np.array([o+(1+dx)*v+h*n,o+(1.6+dx)*v+1.3*h*n])[::-1]
y=np.array([o,o+v])[::-1]
z=make_z(x,y,126.2-4.2j,True)
args=tuple(tuple(z[p+s] for s in ('p0','p1','n')) for p in ('o','s'))
if os.environ['ROUTE']=='force-frame':
    orig=tg._collinear_frames
    tg._collinear_frames=lambda a,b,c,d,e,f,g,t: orig(a,b,c,d,e,f,g,.01*t)
try:
    got=tg.thin_gap_moments(*args,z['k'],True,max_depth=5 if os.environ['ROUTE']=='force-frame' else 24)[0]
except FloatingPointError as exc:
    assert os.environ['ROUTE']!='force-frame'
    print(exc)
else:
    assert os.environ['ROUTE']=='force-frame'
    ref=full_reference(z,256); ctrl=full_reference(z,128)
    norm=lambda x: np.linalg.norm(x.reshape(2,-1),axis=1)
    allowance=1e-9*np.maximum(norm(ref),np.finfo(float).eps)
    print(norm(got-ref)/allowance,norm(ref-ctrl)/allowance)
PY
done
```

New measurements used a Linux CPU; Windows, a physical 32 GB desktop and extreme coordinate scales remain outside this verification.
