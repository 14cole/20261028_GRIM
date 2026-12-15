#!/bin/bash
# Runs after the airfoil sweep. A: timed PR #61 driver runs (serial). B: coverage and audits (4 parallel, not timed).
until [ -e SCRATCH/out/sw/alldone ]; do sleep 20; done
cd SCRATCH/s; O=SCRATCH/out/b61
b() { tag=$1; tree=$2; shift 2; [ -s $O/$tag.json ] || python bx.py SCRATCH/t/$tree/tools/GHOST $O/$tag.json "$@" > $O/$tag.log 2>&1; }
for case in apart520 probe17; do
  b ${case}_new_on_s1 p61 $case compressed --direct --reference $O/${case}_lu.npz
  b ${case}_old_on_s1 p61old $case compressed --direct --reference $O/${case}_lu.npz
  b ${case}_old_on_s2 p61old $case compressed --direct --reference $O/${case}_lu.npz --seed 7
  b ${case}_new_on_s2 p61 $case compressed --direct --reference $O/${case}_lu.npz --seed 7
  b ${case}_new_on_t1 p61 $case compressed --direct --reference $O/${case}_lu.npz --threads 1
  b ${case}_old_on_t1 p61old $case compressed --direct --reference $O/${case}_lu.npz --threads 1
  b ${case}_new_off_s1 p61 $case compressed --reference $O/${case}_lu.npz
done
b probe17_main_off_s1 main probe17 compressed --reference $O/probe17_lu.npz
b apart260_new_on_s1 p61 apart260 compressed --direct --reference $O/apart260_lu.npz
b apart260_old_on_s1 p61old apart260 compressed --direct --reference $O/apart260_lu.npz
b apart260_new_off_s1 p61 apart260 compressed --reference $O/apart260_lu.npz
GHOST_HMATRIX_PROJECTION_CHECK=1 b apart520_comb_both comb apart520 compressed --direct --reference $O/apart520_lu.npz
for t in p61 p61old; do for th in 1 4; do python3 m611.py SCRATCH/t/$t/tools/GHOST SCRATCH/geo/rotated80.geo 1.46 SCRATCH/out/m611/${t}_trace_t$th.json trace=1 threads=$th > SCRATCH/out/m611/${t}_trace_t$th.log 2>&1; done; python3 m611.py SCRATCH/t/$t/tools/GHOST SCRATCH/geo/rotated80.geo 1.46 SCRATCH/out/m611/${t}_t4.json threads=4 > SCRATCH/out/m611/${t}_t4.log 2>&1; done
echo done > $O/done
bash trun.sh l61a.txt 4 SCRATCH/out/r61
bash trun.sh l61b.txt 4 SCRATCH/out/r61
bash trun.sh laud.txt 4 SCRATCH/out/aud aud63.py
P=SCRATCH/out/stock
a() { tag=$1; root=$2; flags=$3; shift 3; [ -s $P/$tag.log ] || ( cd SCRATCH/t/$root/tools/GHOST && env $flags python scripts/benchmark_twod_asymmetric.py "$@" > $P/$tag.log 2>&1; echo "exit $?" >> $P/$tag.log ); }
for v in "both comb GHOST_2D_DIRECT_FLUX=1:GHOST_HMATRIX_PROJECTION_CHECK=1" "plain comb X=1" "main main X=1" "p63 p63 X=1" "flux comb GHOST_2D_DIRECT_FLUX=1" "proj comb GHOST_HMATRIX_PROJECTION_CHECK=1"; do
  set -- $v; f=$(echo $3 | tr ':' ' ')
  ( a sheet192_$1 $2 "$f" sheet192 audit --sheet-pair disk ) &
  ( a foil2_$1 $2 "$f" foil2 audit ) &
  ( a sheet40_$1 $2 "$f" sheet40 audit ) &
  ( a slabs4_$1 $2 "$f" slabs4 audit ) &
  wait
done
echo done > $P/done; touch SCRATCH/out/chain14.done
