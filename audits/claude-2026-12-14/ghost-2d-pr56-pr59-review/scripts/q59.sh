#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; G=SCRATCH/geo; O=SCRATCH/out; g=$G/c_base.geo; A="profile=1 keepmesh=1 step=30 ram=0.7"
h() { python hx.py "$@" > /dev/null 2>&1; }
r() { T=$1; tag=$2; shift 2; [ -s $O/r59_${tag}_$T.json ] || h SCRATCH/t/$T/tools/GHOST $g 1 meters auto $O/r59_${tag}_$T.json $A save=$O/r59_${tag}_$T.npz "$@"; }
for T in main p59; do
  r $T ok; r $T reject sheetfault=reject; r $T nocorr sheetfault=nocorr; r $T wrongsign sheetfault=wrongsign; r $T nan sheetfault=nan
done
h SCRATCH/t/p59/tools/GHOST $g 1 meters dense $O/r59_dense.json step=30 save=$O/r59_dense.npz
T=p59
r $T tiledref forcetiled=both
r $T rejTM sheetfault=reject faultpol=TM; r $T rejTE sheetfault=reject faultpol=TE
r $T b4c2 sheetfault=reject batch=4 faultcall=2; r $T b4c5 sheetfault=reject batch=4 faultcall=5; r $T b4ok batch=4
for m in memory disk; do d=SCRATCH/tmpd/$m; mkdir -p $d; r $T pair_$m sheetfault=reject pair=$m tmpdir=$d; r $T pairok_$m pair=$m; done
r $T second sheetfault=reject faultall=1
r $T interrupt sheetfault=interrupt; r $T memerr sheetfault=memerr
r $T thr2 sheetfault=reject athreads=2; r $T thr2ok athreads=2
r $T trace sheetfault=reject rsstrace=1; r $T tiledtrace forcetiled=both rsstrace=1
A="profile=1 keepmesh=1 step=30"
for v in 0.5 0.45 0.4 0.35; do r $T ram$v sheetfault=reject ram=$v; done
r $T ramnone sheetfault=reject
[ -s $O/r59_forced_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1 meters compressed $O/r59_forced_p59.json step=30 sheetfault=reject
[ -s $O/r59_mf_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1,1.3 meters auto $O/r59_mf_p59.json profile=1 keepmesh=1 step=30 ram=0.7 sheetfault=reject faultcall=3 save=$O/r59_mf_p59.npz
[ -s $O/r59_mfok_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1,1.3 meters auto $O/r59_mfok_p59.json profile=1 keepmesh=1 step=30 ram=0.7 save=$O/r59_mfok_p59.npz
[ -s $O/r59_mftiled_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1,1.3 meters auto $O/r59_mftiled_p59.json profile=1 keepmesh=1 step=30 ram=0.7 forcetiled=both save=$O/r59_mftiled_p59.npz
[ -s $O/r59_adapt_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1 meters auto $O/r59_adapt_p59.json profile=1 step=30 ram=0.7 sheetfault=reject faultcall=1 save=$O/r59_adapt_p59.npz
[ -s $O/r59_adaptok_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1 meters auto $O/r59_adaptok_p59.json profile=1 step=30 ram=0.7 save=$O/r59_adaptok_p59.npz
[ -s $O/r59_adapttiled_p59.json ] || h SCRATCH/t/p59/tools/GHOST $g 1 meters auto $O/r59_adapttiled_p59.json profile=1 step=30 ram=0.7 forcetiled=both save=$O/r59_adapttiled_p59.npz
