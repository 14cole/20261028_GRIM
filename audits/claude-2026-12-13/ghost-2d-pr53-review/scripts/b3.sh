#!/bin/bash
# batch 3 (one core, memory heavy): 11k dense audits, fault injection on the real operator, bistatic, regression
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for e in standard both; do python hx.py PR53/tools/GHOST WORK/geo/bridge60_x2.5.geo 2.5 meters audit WORK/out/big_bridge60_$e.json exp=$e step=30 > /dev/null 2>&1; done
python hx.py PR53/tools/GHOST WORK/geo/bodies600_x2.5.geo 2.5 meters audit WORK/out/big_bodies600_both.json exp=both step=30 > /dev/null 2>&1
python hx.py PR53/tools/GHOST WORK/geo/bodies600_x2.5.geo 2.5 meters audit WORK/out/big_bodies600_standard.json exp=standard step=30 > /dev/null 2>&1
for seed in 1 2 3 4; do for e in standard weighted; do for v in 1e-2 1e-6; do
  python hx.py PR53/tools/GHOST WORK/geo/bridge60.geo 1 meters audit WORK/out/spike_${e}_${v}_$seed.json exp=$e spike=$v,$seed step=30 > /dev/null 2>&1; done; done; done
for e in standard both; do python hx.py PR53/tools/GHOST WORK/geo/bridge60.geo 1 meters audit WORK/out/bi_bridge60_$e.json exp=$e step=60 bistatic=2 > /dev/null 2>&1; done
# regression: main vs PR default, saved fields
for c in bodies600 bridge60; do python hx.py MAIN/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_main.json step=30 save=WORK/out/reg_${c}_main.npz > /dev/null 2>&1
  python hx.py PR53/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_std.json exp=standard step=30 save=WORK/out/reg_${c}_std.npz > /dev/null 2>&1
  python hx.py PR53/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_both1.json exp=both step=30 save=WORK/out/reg_${c}_both1.npz > /dev/null 2>&1
  python hx.py PR53/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_both2.json exp=both step=30 save=WORK/out/reg_${c}_both2.npz > /dev/null 2>&1
  python hx.py PR53/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_both4t.json exp=both step=30 threads=4 save=WORK/out/reg_${c}_both4t.npz > /dev/null 2>&1; done
python hx.py MAIN/tools/GHOST WORK/geo/bodies600.geo 1 meters dense WORK/out/reg_dense_main.json step=30 save=WORK/out/reg_dense_main.npz > /dev/null 2>&1
python hx.py PR53/tools/GHOST WORK/geo/bodies600.geo 1 meters dense WORK/out/reg_dense_both.json exp=both step=30 save=WORK/out/reg_dense_both.npz > /dev/null 2>&1
python hx.py PR53/tools/GHOST WORK/geo/bodies600.geo 1 meters compressed WORK/out/reg_typo.json exp=typo step=90 > /dev/null 2>&1
