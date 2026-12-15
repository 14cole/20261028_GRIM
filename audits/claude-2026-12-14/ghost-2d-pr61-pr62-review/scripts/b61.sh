#!/bin/bash
# PR #61 benchmark driver, fresh process per solve, alternating order, three validation seeds
until [ -e SCRATCH/out/tm/done ]; do sleep 20; done
cd SCRATCH/s; G=SCRATCH/t/p61/tools/GHOST; O=SCRATCH/out/b61
b() { tag=$1; shift; [ -s $O/$tag.json ] || python bx.py $G $O/$tag.json "$@" > $O/$tag.log 2>&1; }
for case in apart520 probe17; do
  b ${case}_dense $case dense --save $O/${case}_lu.npz
  b ${case}_off_s1 $case compressed --reference $O/${case}_lu.npz
  b ${case}_on_s1 $case compressed --direct --reference $O/${case}_lu.npz
  b ${case}_on_s2 $case compressed --direct --reference $O/${case}_lu.npz --seed 7
  b ${case}_off_s2 $case compressed --reference $O/${case}_lu.npz --seed 7
  b ${case}_off_s3 $case compressed --reference $O/${case}_lu.npz --seed 990017
  b ${case}_on_s3 $case compressed --direct --reference $O/${case}_lu.npz --seed 990017
done
b apart1040_on_s1 apart1040 compressed --direct
b apart1040_on_s2 apart1040 compressed --direct --seed 7
b apart260_dense apart260 dense --save $O/apart260_lu.npz
b apart260_off_s1 apart260 compressed --reference $O/apart260_lu.npz
b apart260_on_s1 apart260 compressed --direct --reference $O/apart260_lu.npz
b apart520_on_t1 apart520 compressed --direct --reference $O/apart520_lu.npz --threads 1
b apart520_off_t1 apart520 compressed --reference $O/apart520_lu.npz --threads 1
b probe17_on_t1 probe17 compressed --direct --reference $O/probe17_lu.npz --threads 1
b probe17_off_t1 probe17 compressed --reference $O/probe17_lu.npz --threads 1
echo done > $O/done
# Pass 3: the three audit commands on the combined tree (both flags), the combined tree without flags, and main
P=SCRATCH/out/p3
a() { tag=$1; root=$2; flags=$3; shift 3; [ -s $P/$tag.log ] || ( cd SCRATCH/t/$root/tools/GHOST && env $flags python scripts/benchmark_twod_asymmetric.py "$@" > $P/$tag.log 2>&1; echo "exit $?" >> $P/$tag.log ); }
for v in "both comb GHOST_2D_DIRECT_FLUX=1:GHOST_HMATRIX_PROJECTION_CHECK=1" "plain comb X=1" "main main X=1"; do
  set -- $v; f=$(echo $3 | tr ':' ' ')
  a foil2_$1 $2 "$f" foil2 audit
  a sheet40_$1 $2 "$f" sheet40 audit --degree 3 --sheet-pair disk
  a rotated80_$1 $2 "$f" rotated80 audit --experiment weighted
done
echo done > $P/done
