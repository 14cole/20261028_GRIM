# Linux only. Set PY to the reviewed interpreter, MAIN and TEST to tools/GHOST roots, OUT to a new directory.
set -eu
mkdir "$OUT"
export GHOST_2D_MIRROR_LU=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for pass in 1 2 3;do
for item in coat:1.55 pair:1.45 gap:1;do
name=${item%:*}
order="C D"
if [ "$pass" = 2 ];then order="D C";fi
for arm in $order;do
root=$MAIN
export GHOST_HMATRIX_COMPACT_SAMPLING=0
if [ "$arm" = D ];then root=$TEST;export GHOST_HMATRIX_COMPACT_SAMPLING=1;fi
"$PY" -IB src/worker.py "$root" "$name" "${item#*:}" compressed 1 "$OUT/$name-$pass-$arm.json"
done
done
done
