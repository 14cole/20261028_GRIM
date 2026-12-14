#!/bin/bash
# Timing series: one process at a time, 1 thread, rotated order.  usage: t8.sh TAG REPS SCENE...
R=SCRATCH
tag=$1; reps=$2; shift 2
cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
if [ -n "$CFGS" ]; then orders=("$CFGS" "$CFGS2" "$CFGS"); else orders=("sep mem disk main p54" "disk p54 mem sep main" "mem main sep p54 disk"); fi
for m in "$@"; do f=$(python3 -c "print('%.6f' % ($m*4/350))")
  for ((r=0; r<reps; r++)); do
    for c in ${orders[$((r%3))]}; do
      case $c in sep) t=p55; x="pair=separate";; mem) t=p55; x="pair=memory";; disk) t=p55; x="pair=disk";; main) t=main; x="";; p54) t=p54; x="";; esac
      o=$R/out/${tag}_sc${m}_${c}_r$r
      python hx.py $R/t/$t/tools/GHOST $R/geo/sc$m.geo $f meters compressed $o.json threads=1 rows=64 cachemon=1 save=$o.npz $x > $o.log 2>&1
    done
  done
done
