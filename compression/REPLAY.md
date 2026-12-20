# Replaying G2D-0012

Linux, one BLAS and assembly thread, NumPy 2.4.6 and SciPy 1.17.1 on Python 3.13. Use Bash in a disposable clone. Inspect the code and patches before running. Use an unused directory, several GiB of scratch, and enough RAM for the dense solve. The public G2D-0010 kit and this research each use an isolated solver tree. The two overlays are experimental inputs. They must never be applied to a product checkout.

Set HERE to this compression directory's absolute path. Set TMPDIR to local temporary storage and start from the repository root with both pinned Git objects available. To obtain the prior evidence object, fetch 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14 from the repository. To keep generated code and solution data out of Git, use git archive.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH BALANCE ALLOW MEASURE
LAB=$(mktemp -d)
mkdir "$LAB/src"
git archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$LAB/src"
git archive 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14 benchmarks/ghost-2d-interface-controls-9031e3af | tar -xf - -C "$LAB"
KIT="$LAB/benchmarks/ghost-2d-interface-controls-9031e3af"
cd "$LAB/src"
git -c core.autocrlf=false apply --whitespace=nowarn "$KIT/01-qr-correction-recovery.patch"
git -c core.autocrlf=false apply --whitespace=nowarn "$KIT/06-weighted-interface-correction.patch"
cd "$LAB"
export TRIAL_TREE="$LAB/trial"
python3 "$HERE/configure.py" "$LAB/src" "$TRIAL_TREE"
python3 "$HERE/study.py" mid 2304 400 base,C,28,0,1 b28,C,28,1,.25 b29,C,29,1,.25 b30,C,30,1,.25
python3 "$HERE/ablate.py" "$TRIAL_TREE" factors mid
python3 "$HERE/study.py" low 2208 400 base,C,28,1,1 b28,C,28,1,.25 b29,C,29,1,.25 b30,C,30,1,.25 weak,A,28,1,1
python3 "$HERE/study.py" high 2400 400 base,C,28,1,1 b28,C,28,1,.25 b29,C,29,1,.25 b30,C,30,1,.25 weak,A,28,1,1
for n in 384 768 1536
do
    python3 "$HERE/study.py" "ring$n" "$n" 400 ref,C,28,0,1 safe,C,28,2,.25
done
python3 "$HERE/study.py" slim 1536 100 ref,C,28,0,1 safe,C,28,2,.25
for n in 2048 2208 2304 2352 2400
do
    python3 "$HERE/probe.py" "$TRIAL_TREE" "S$n:scale:$n:C:28"
done
for n in 2208 2400
do
    python3 "$HERE/probe.py" "$TRIAL_TREE" "a$n:build:$n:A:28"
done
for n in 1536 1792 1920 2000 2048 2112 2144 2176 2192 2208 2224 2240 2256 2272 2288 2304 2320 2336 2352 2368 2384 2400 2416 2432 2480 2560
do
    python3 "$HERE/probe.py" "$TRIAL_TREE" "L$n:layout:$n:C:28"
done
python3 "$HERE/report.py" "$LAB"
```

The original low, mid and high runs used trial with modes 0 and 1. A second disposable copy trial2 added mode 2 and a pre-assembly layout probe. The supplied harness combines both. Mode 0 keeps the original row selection. Mode 1 moves the midpoint back one in every other leaf, clipped to its start. Mode 2 only moves if the distinct density-block count increases and all leaf centers fit the sample cap. It uses the same selection as mode 1 on low, mid and high. Retain the layout counterexamples when testing other shapes. A sample can include extra random rows if there are fewer leaves than the minimum sample count. The layout CSV describes leaf centers alone. The trace site counts use quarters of the order before spatial permutation, valid for these equal-sided two-interface fixtures. The guard itself uses the layout offsets.

A cell spec is label, method, fit seed, balance mode and list allowance multiplier. A uses weak flux. C extends direct flux to these closed, consistently oriented TYPE 3/5 loops using the prior eligibility checks. Both include the reviewed weighted research path with an extra row multiplier. Probe mode build stops on acceptance or the first operator rejection before any tile replay. Probe mode scale stops after calibration. Layout stops before fetching coefficients. These are diagnostic stops.

In each solve cohort the compressed children write temporary coefficient and retained-residual blocks. The dense child checks the excitation digest, computes all-row errors for every column and checks the full field against an independent solve on the same mesh. The digest identifies the row-major complex field array. The dense residual is decomposed as b−Ax = (b−Hx) + (H−A)x. Use maxima as diagnostics, never add them as equalities. The dense solve runs with angular compression off. The compressed path uses auto. The fit seeds vary while the independent validation stream is fixed for comparisons. The direct-flux hook is absent from the reference.

The [offline check](verify.py) recomputes the field and score tables using the stored outputs and per-column dense residual summaries. Run with assertions enabled on the documented stack. Field arrays are small. Dense matrices, solution currents and diagnostic workspaces are omitted. Reconstructing the residual contractions requires the replay. All process times include trace hooks. Wall times overlap unrelated jobs. One high dense reference was briefly paused locally to bound simultaneous scratch peaks. Exclude its wall time from comparisons. No production process was paused.
