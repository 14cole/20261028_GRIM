#!/bin/bash
# Functional probes for PR 54 / PR 55 (not timed).  usage: p8b.sh STREAM
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd $R/s; P55=$R/t/p55/tools/GHOST; P54=$R/t/p54/tools/GHOST; MAIN=$R/t/main/tools/GHOST; G=$R/geo; O=$R/out
h() { python hx.py "$@" > /dev/null 2>&1; }
case $1 in
1) # PR 55 lifecycle and fallback on the 1,527-unknown scene
  f=4.342857; g=$G/sc380.geo
  h $P55 $g $f meters compressed $O/L_ref_sep.json pair=separate save=$O/L_ref_sep.npz
  h $P55 $g $f meters compressed $O/L_ref_mem.json pair=memory save=$O/L_ref_mem.npz
  h $P55 $g $f meters compressed $O/L_bogus.json pair=bogus
  h $P55 $g $f meters compressed $O/L_notmp.json pair=disk tmpdir=$R/does_not_exist ref=$O/L_ref_sep.npz save=$O/L_notmp.npz
  h $P55 $g $f meters compressed $O/L_shm.json pair=disk tmpdir=/dev/shm save=$O/L_shm.npz
  for m in corrupt truncate writefail loadmem nospace interrupt; do
    d=$R/tmpd/$m; mkdir -p $d
    h $P55 $g $f meters compressed $O/L_${m}.json pair=disk tmpdir=$d spoolfault=$m save=$O/L_${m}.npz
    h $P55 $g $f meters auto $O/L_${m}_auto.json pair=disk tmpdir=$d spoolfault=$m save=$O/L_${m}_auto.npz
  done
  h $P55 $g $f meters compressed $O/L_lowmem_mem.json pair=memory "env=GHOST_MAX_SOLVE_GB:0.22" save=$O/L_lowmem_mem.npz
  h $P55 $g $f meters compressed $O/L_lowmem_disk.json pair=disk "env=GHOST_MAX_SOLVE_GB:0.22" save=$O/L_lowmem_disk.npz
  h $P55 $g $f meters compressed $O/L_lowmem_sep.json pair=separate "env=GHOST_MAX_SOLVE_GB:0.22"
  for m in separate memory disk; do
    h $P55 $g $f meters compressed $O/L_thr4_$m.json pair=$m threads=4 save=$O/L_thr4_$m.npz
    h $P55 $g $f meters compressed $O/L_b16_$m.json pair=$m batch=16 save=$O/L_b16_$m.npz
    h $P55 $g $f meters compressed $O/L_bi_$m.json pair=$m bistatic=10 step=60 save=$O/L_bi_$m.npz
    h $P55 $g 4.342857,4.6 meters compressed $O/L_sweep_$m.json pair=$m save=$O/L_sweep_$m.npz
    h $P55 $g $f meters auto $O/L_auto_$m.json pair=$m save=$O/L_auto_$m.npz
  done
  ;;
2) # PR 54: automatic fallback after rejection, experiment modes, P2/P3, bistatic on mixed sheets
  g=$G/sheet40.geo
  for m in nocorr nan wrongsign; do h $P54 $g 1 meters auto $O/M_auto_$m.json sheetfault=$m save=$O/M_auto_$m.npz; done
  h $P54 $g 1 meters dense $O/M_dense.json save=$O/M_dense.npz
  for e in contact weighted both; do for t in main p54; do
    h $R/t/$t/tools/GHOST $g 1 meters audit $O/M_sheet40_${t}_$e.json exp=$e
    h $R/t/$t/tools/GHOST $G/c_base.geo 1 meters audit $O/M_cbase_${t}_$e.json exp=$e step=15
  done; done
  for d in 2 3; do for t in main p54; do h $R/t/$t/tools/GHOST $g 1 meters audit $O/M_sheet40_${t}_p$d.json degree=$d step=15; done
    for m in separate memory disk; do h $P55 $g 1 meters audit $O/M_sheet40_p55${m}_p$d.json degree=$d step=15 pair=$m save=$O/M_sheet40_p55${m}_p$d.npz; done; done
  for t in main p54; do h $R/t/$t/tools/GHOST $g 1 meters audit $O/M_sheet40_${t}_bi.json bistatic=10 step=30; done
  ;;
3) # larger dense audits with pairing, and paired-coefficient check on more geometries
  h $P55 $G/sc2180.geo 24.914286 meters audit $O/D_sc2180_memory.json pair=memory step=15 save=$O/D_sc2180_memory.npz
  h $P55 $G/sc2180.geo 24.914286 meters audit $O/D_sc2180_separate.json pair=separate step=15 save=$O/D_sc2180_separate.npz
  h $P55 $G/sc2800.geo 32.000000 meters audit $O/D_sc2800_disk.json pair=disk step=15 save=$O/D_sc2800_disk.npz
  for g in c_hi c_lossy c_rev c_two c_gap bridge60 tilted60 r_cardface; do h $P55 $G/$g.geo 1 meters compressed $O/pc_$g.json pair=memory paircheck=40 step=30; done
  ;;
esac
