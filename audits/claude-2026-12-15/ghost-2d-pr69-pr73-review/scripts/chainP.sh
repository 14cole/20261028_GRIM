#!/bin/bash
# Quiet-machine phase: everything strictly serial, fresh process per run, trees alternated inside each repeat.
cd SCRATCH/s
while pgrep -f "trun.sh|chain69" > /dev/null; do sleep 20; done
for p in $(pgrep -f "t71.py.*mp=1"); do kill $p; done
mkdir -p SCRATCH/out/perf SCRATCH/out/sheet SCRATCH/out/n2 SCRATCH/out/u2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
# 1. kernel microbenchmark and node-ID timing (short)
for i in 1 2; do for l in main_shipped p72_shipped; do python3 t72.py SCRATCH/t/p72/tools/GHOST SCRATCH/lib/far_$l.so SCRATCH/out/n2/${l}_$i.json > SCRATCH/out/n2/${l}_$i.log 2>&1; done; done
for i in 1 2; do for t in main p70; do python3 u70.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/u2/u70_${t}_$i.json > SCRATCH/out/u2/u70_${t}_$i.log 2>&1; done; done
# 2. sheet-scale disk pairing, 30,212 unknowns, 4 threads (the script's default), compact sampling off/on
unset OMP_NUM_THREADS OPENBLAS_NUM_THREADS MKL_NUM_THREADS
for i in 1 2 3; do
  for cfg in main:0 p73:0 p73:1; do t=${cfg%%:*}; c=${cfg##*:}
    (cd SCRATCH/t/$t/tools/GHOST && GHOST_HMATRIX_COMPACT_SAMPLING=$c python scripts/benchmark_twod_sheet_scale.py disk --out SCRATCH/out/sheet/disk_${t}_c${c}_$i.json > SCRATCH/out/sheet/disk_${t}_c${c}_$i.log 2>&1)
  done
done
echo done > SCRATCH/out/sheet/alldone
# 3. full solves, 1 thread, main / #71 / #72 / combined
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in 1 2; do
  for t in main p71 p72 comb; do
    for c in foil2:1 foil2:2 foil2:3 bodies600:1 bodies600:2 slabs4:1 bridge600:2; do case=${c%%:*}; d=${c##*:}
      python3 bq.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/perf/${case}_p${d}_${i}__$t.json $case degree=$d > SCRATCH/out/perf/${case}_p${d}_${i}__$t.log 2>&1
    done
    for d in 1 2 3; do python3 tx.py SCRATCH/t/$t/tools/GHOST SCRATCH/geo/egg_coat.geo 1 meters compressed SCRATCH/out/perf/egg_p${d}_${i}__$t.json degree=$d > SCRATCH/out/perf/egg_p${d}_${i}__$t.log 2>&1; done
    python3 tx.py SCRATCH/t/$t/tools/GHOST SCRATCH/geo/rt_n90.geo 1.46 meters compressed SCRATCH/out/perf/rtn90_p3_${i}__$t.json degree=3 > SCRATCH/out/perf/rtn90_p3_${i}__$t.log 2>&1
  done
done
echo done > SCRATCH/out/perf/alldone
