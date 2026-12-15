#!/bin/bash
# Timed PR #61 driver runs for the updated revision (rerun after the wrapper learned --check-native), serial, after the parallel batches.
until [ -e SCRATCH/out/chain14.done ]; do sleep 20; done
cd SCRATCH/s; O=SCRATCH/out/b61
for f in $O/*.json; do grep -q "has no attribute 'check_native'" $f && mv $f $f.harness_error; done
b() { tag=$1; tree=$2; shift 2; [ -s $O/$tag.json ] || python bx.py SCRATCH/t/$tree/tools/GHOST $O/$tag.json "$@" > $O/$tag.log 2>&1; }
for case in apart520 probe17; do
  b ${case}_new_on_s1 p61 $case compressed --direct --check-native --reference $O/${case}_lu.npz
  b ${case}_old_on_s3 p61old $case compressed --direct --reference $O/${case}_lu.npz
  b ${case}_new_on_s2 p61 $case compressed --direct --check-native --reference $O/${case}_lu.npz --seed 7
  b ${case}_old_on_t2 p61old $case compressed --direct --reference $O/${case}_lu.npz --threads 1
  b ${case}_new_on_t1 p61 $case compressed --direct --check-native --reference $O/${case}_lu.npz --threads 1
  b ${case}_new_on_s3 p61 $case compressed --direct --check-native --reference $O/${case}_lu.npz --seed 990017
  b ${case}_new_off_s1 p61 $case compressed --reference $O/${case}_lu.npz
done
b probe17_main_off_s1 main probe17 compressed --reference $O/probe17_lu.npz
b apart260_new_on_s1 p61 apart260 compressed --direct --check-native --reference $O/apart260_lu.npz
b apart260_old_on_s2 p61old apart260 compressed --direct --reference $O/apart260_lu.npz
b apart260_new_off_s1 p61 apart260 compressed --reference $O/apart260_lu.npz
GHOST_HMATRIX_PROJECTION_CHECK=1 b apart520_comb_both comb apart520 compressed --direct --check-native --reference $O/apart520_lu.npz
b apart520_comb_off comb apart520 compressed --reference $O/apart520_lu.npz
touch SCRATCH/out/chain14b.done
