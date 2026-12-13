#!/bin/bash
# threshold sensitivity of the corrected rule: min cluster, reach, count, fraction, continuous span (reaches), veto
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for c in s4_6e-4 bridge60 bodies600 bridge600 tilted60; do
  for p in 512,.02,64,.06,10,1 512,.02,64,.06,0,1 512,.02,64,.06,10,0 512,.02,64,.06,0,0 512,.02,64,.06,5,1 512,.02,64,.06,20,1 512,.02,64,.06,40,1 1024,.02,64,.06,10,1 2048,.02,64,.06,10,1 512,.01,64,.06,10,1 512,.005,64,.06,10,1 512,.05,64,.06,10,1 512,.1,64,.06,10,1 512,.02,64,.02,10,1 512,.02,64,.12,10,1 512,.02,16,.01,10,1; do
    python hx.py NEW/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/sens_${c}_$p.json exp=contact contact=$p step=30 > /dev/null 2>&1; done; done
# unchanged standard behaviour and determinism: saved fields
for c in bridge60 bodies600; do for t in old new; do python hx.py WORK/t/$t/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_${t}_standard.json exp=standard step=30 save=WORK/out/reg_${c}_${t}_standard.npz > /dev/null 2>&1
  python hx.py WORK/t/$t/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_${t}_both.json exp=both step=30 save=WORK/out/reg_${c}_${t}_both.npz > /dev/null 2>&1
  python hx.py WORK/t/$t/tools/GHOST WORK/geo/$c.geo 1 meters compressed WORK/out/reg_${c}_${t}_weighted.json exp=weighted step=30 save=WORK/out/reg_${c}_${t}_weighted.npz > /dev/null 2>&1; done; done
python hx.py NEW/tools/GHOST WORK/geo/bodies600.geo 1 meters dense WORK/out/reg_typo_dense.json exp=typo step=90 > /dev/null 2>&1
python hx.py NEW/tools/GHOST WORK/geo/bodies600.geo 1 meters compressed WORK/out/reg_both4t.json exp=both step=30 threads=4 save=WORK/out/reg_both4t.npz > /dev/null 2>&1
