# Shared paths for the G2D-0080 launchers. Everything lives under one scratch root given as ROOT.
S=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); O=$S/o
M=$S/w/main/tools/GHOST; F=$S/ev/tools/GHOST/studies/fmm_backend
CH=$S/ev/challenge/benchmarks/ghost-2d-p1-construction-0077/challenge
export TMPDIR=$S/tmp PYTHONDONTWRITEBYTECODE=1
# run THREADS OUTFILE [VAR=value ...] -- CASE MODE ARM
run() { local t=$1 f=$2; shift 2; local envs=(); while [ "$1" != "--" ]; do envs+=("$1"); shift; done; shift
  env "${envs[@]}" THREADS=$t OMP_NUM_THREADS=$t OPENBLAS_NUM_THREADS=$t MKL_NUM_THREADS=$t python3 -B $S/s/fmm1.py $M $F $CH "$@" $O 2>>$O/err.log | tail -1 >> $O/$f; }
