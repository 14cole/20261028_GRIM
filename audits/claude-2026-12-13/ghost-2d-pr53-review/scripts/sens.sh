#!/bin/bash
# threshold sensitivity of the contact rule (in-memory re-implementation with parameters): sens.sh R "cases"
R=$1; cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for c in $2; do
  for p in 512,.02,64,.06 256,.02,64,.06 1024,.02,64,.06 2048,.02,64,.06 512,.005,64,.06 512,.01,64,.06 512,.05,64,.06 512,.1,64,.06 512,.02,16,.06 512,.02,128,.06 512,.02,64,.02 512,.02,64,.12 512,.02,16,.01 256,.05,16,.01; do
    python hx.py $R/t/p53/tools/GHOST $R/geo/$c.geo 1 meters compressed $R/out/sens_${c}_$p.json exp=contact contact=$p step=30 > /dev/null 2>&1
  done
done
