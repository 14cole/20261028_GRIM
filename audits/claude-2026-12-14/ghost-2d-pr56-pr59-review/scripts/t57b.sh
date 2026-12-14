#!/bin/bash
# PR 57 script as shipped (4 threads), each mode in a fresh process; separate and disk twice in rotated order.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
O=SCRATCH/out; cd SCRATCH/t/p57/tools/GHOST
run() { python -u scripts/benchmark_twod_sheet_scale.py $1 --threads $3 --out $O/b57_$1_t$3_r$2.json > $O/b57_$1_t$3_r$2.log 2>&1; }
for m in separate disk full corrupt; do run $m 0 4; done
for m in disk separate; do run $m 1 4; done
python scripts/benchmark_twod_sheet_scale.py compare $O/b57_separate_t4_r0.json $O/b57_disk_t4_r0.json $O/b57_full_t4_r0.json $O/b57_corrupt_t4_r0.json $O/b57_disk_t4_r1.json $O/b57_separate_t4_r1.json > $O/b57_compare.txt 2>&1
echo done > $O/timed2_done.txt
