#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
O=SCRATCH/out; G=SCRATCH/geo; cd SCRATCH/s
# (a) attribution of the disk-mode assembly spike
python hx.py SCRATCH/t/p57/tools/GHOST $G/sc7770.geo 88 meters compressed $O/tr57_disk_x.json threads=4 pair=disk rsstrace=1 xtrace=2000000 > /dev/null 2>&1
python hx.py SCRATCH/t/p57/tools/GHOST $G/sc7770.geo 88 meters compressed $O/tr57_disk_t1.json threads=1 pair=disk rsstrace=1 > /dev/null 2>&1
# (b) Codex's slabs4 case, weighted, main vs PR 56
for T in main p56; do (cd SCRATCH/t/$T/tools/GHOST && python scripts/benchmark_twod_asymmetric.py slabs4 audit --experiment weighted > $O/slabs4_$T.txt 2>&1); done
(cd SCRATCH/t/p56/tools/GHOST && python scripts/benchmark_twod_asymmetric.py rotated80 audit --experiment weighted > $O/rotated80_codex_p56.txt 2>&1)
# (c) combined tree
A=SCRATCH/t/all/tools/GHOST
python hx.py $A $G/rotated80.geo 1.46 meters audit $O/all_rotated80.json exp=weighted opcheck=0 save=$O/all_rotated80.npz > /dev/null 2>&1
python hx.py $A $G/n5_cw_m25.geo 1 meters audit $O/all_n5.json exp=weighted opcheck=0 save=$O/all_n5.npz > /dev/null 2>&1
python hx.py $A $G/rotated80.geo 1.46 meters compressed $O/all_rotated80_std.json exp=standard save=$O/all_rotated80_std.npz > /dev/null 2>&1
B="profile=1 keepmesh=1 step=30 ram=0.7"
python hx.py $A $G/c_base.geo 1 meters auto $O/all_cbase_ok.json $B save=$O/all_cbase_ok.npz > /dev/null 2>&1
python hx.py $A $G/c_base.geo 1 meters auto $O/all_cbase_reject.json $B sheetfault=reject save=$O/all_cbase_reject.npz > /dev/null 2>&1
mkdir -p SCRATCH/tmpd/allw; GHOST_HMATRIX_EXPERIMENT=weighted python hx.py $A $G/c_base.geo 1 meters auto $O/all_cbase_reject_wdisk.json $B sheetfault=reject pair=disk exp=weighted tmpdir=SCRATCH/tmpd/allw save=$O/all_cbase_reject_wdisk.npz > /dev/null 2>&1
python t58.py $A $O/t58_all.json > $O/t58_all.txt 2>&1
(cd $A && for m in separate disk full corrupt; do python -u scripts/benchmark_twod_sheet_scale.py $m --small --threads 4 --out $O/all_small_$m.json > $O/all_small_$m.log 2>&1; done; python scripts/benchmark_twod_sheet_scale.py compare $O/all_small_separate.json $O/all_small_disk.json $O/all_small_full.json $O/all_small_corrupt.json > $O/all_small_compare.txt 2>&1)
(cd SCRATCH/t/p57/tools/GHOST && for m in separate disk; do python -u scripts/benchmark_twod_sheet_scale.py $m --small --threads 4 --out $O/p57_small_$m.json > $O/p57_small_$m.log 2>&1; done)
echo done > $O/post_done.txt
