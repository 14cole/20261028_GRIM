# Source only in a new scratch shell. REPO must contain all three pins.
set -euo pipefail
: "${P:?absolute path to Python}" "${REPO:?absolute clone path}" "${EVIDENCE:?absolute evidence path}"
export P EVIDENCE REPO
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0
LAB=$(mktemp -d)
mkdir -p "$LAB"/{base,trial,fast,batches,nulls,study}
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$LAB/base"
git -C "$REPO" archive fe7e8ce8558a247f0a89e960c19ed14eec9f1263 | tar -xf - -C "$LAB/nulls"
cp -R "$LAB/base/tools" "$LAB/fast/"
cp -R "$LAB/base/tools" "$LAB/trial/"
git -C "$REPO" show 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14:benchmarks/ghost-2d-interface-controls-9031e3af/01-qr-correction-recovery.patch > "$LAB/control.patch"
echo "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c  $LAB/control.patch" | sha256sum -c -
git -C "$LAB/fast" -c core.autocrlf=false apply --whitespace=nowarn "$EVIDENCE/touching.patch"
git -C "$LAB/trial" -c core.autocrlf=false apply --whitespace=nowarn "$LAB/control.patch"
export BASE="$LAB/base/tools/GHOST" FAST="$LAB/fast/tools/GHOST" TRIAL="$LAB/trial/tools/GHOST"
export NULLS="$LAB/nulls" R="$LAB/batches"
cp -R "$EVIDENCE/src" "$LAB/study/"
cd "$LAB/study"
mkdir -p bench raw refine targeted mesh mono
"$P" src/overlay.py "$TRIAL"
echo "e0d90966b048e8063ca1d8e02b0737017324aa73717d7c6366e2978908698132  $TRIAL/ghost_backend/compressed/hmatrix.py" | sha256sum -c -
echo "5c46ba5292f5bca16de961324c14d0a9365ac86d1b8feff8e6d7b7c025b1af12  $FAST/ghost_backend/twod/operators.py" | sha256sum -c -
export G="$TRIAL" PYTHONPATH="$TRIAL:$PWD/src:$NULLS/src"
printf 'Study directory %s\n' "$PWD"
