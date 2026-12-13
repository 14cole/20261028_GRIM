#!/bin/bash
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for p in 512,.02,64,.06,10,0 512,.02,64,.06,0,1 512,.02,64,.06,10,1; do python hx.py NEW/tools/GHOST WORK/geo/bridge60_x5.geo 5 meters compressed WORK/out/iso_x5_$p.json exp=contact contact=$p step=30 > /dev/null 2>&1; done
python hx.py OLD/tools/GHOST WORK/geo/bridge60_x5.geo 5 meters compressed WORK/out/iso_x5_old.json exp=contact step=30 > /dev/null 2>&1
