#!/bin/bash
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for it in bridge60:2.5 bridge60:5 bridge60:7 bodies600:5 bodies100mm:5; do IFS=: read c s <<< "$it"
  python hx.py NEW/tools/GHOST WORK/geo/${c}_x$s.geo $s meters compressed WORK/out/scale_${c}_x${s}_both.json exp=both > /dev/null 2>&1; done
