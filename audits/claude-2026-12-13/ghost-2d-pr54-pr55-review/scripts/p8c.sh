#!/bin/bash
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd $R/s; P55=$R/t/p55/tools/GHOST; P54=$R/t/p54/tools/GHOST; G=$R/geo; O=$R/out
h() { python hx.py "$@" > /dev/null 2>&1; }
f=4.342857; g=$G/sc380.geo
for m in writefail interrupt; do d=$R/tmpd/${m}2; mkdir -p $d; h $P55 $g $f meters compressed $O/L2_${m}.json pair=disk tmpdir=$d spoolfault=$m spoolafter=10 save=$O/L2_${m}.npz; done
for v in 0.2 0.15 0.1 0.05; do for m in memory disk separate; do h $P55 $g $f meters compressed $O/L2_lowmem${v}_$m.json pair=$m "env=GHOST_MAX_SOLVE_GB:$v" step=30; h $P55 $g $f meters auto $O/L2_lowmem${v}_${m}_auto.json pair=$m "env=GHOST_MAX_SOLVE_GB:$v" step=30; done; done
h $P55 $G/sc1150.geo 13.142857 meters auto $O/L2_auto1150_disk.json pair=disk step=30 save=$O/L2_auto1150_disk.npz
h $P55 $G/sc1150.geo 13.142857 meters auto $O/L2_auto1150_corrupt.json pair=disk step=30 spoolfault=corrupt tmpdir=$R/tmpd save=$O/L2_auto1150_corrupt.npz
h $P55 $G/sc1150.geo 13.142857 meters auto $O/L2_auto1150_loadmem.json pair=disk step=30 spoolfault=loadmem tmpdir=$R/tmpd save=$O/L2_auto1150_loadmem.npz
h $P54 $G/c_base.geo 1 meters auto $O/L2_auto_cbase.json step=30 save=$O/L2_auto_cbase.npz
h $P54 $G/c_base.geo 1 meters auto $O/L2_auto_cbase_nocorr.json step=30 sheetfault=nocorr save=$O/L2_auto_cbase_nocorr.npz
h $P54 $G/c_base.geo 1 meters dense $O/L2_dense_cbase.json step=30 save=$O/L2_dense_cbase.npz
