#!/bin/bash
# Re-review functional batteries (not timed).  usage: q1.sh STREAM
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd $R/s; P55=$R/t/p55/tools/GHOST; P54=$R/t/p54/tools/GHOST; MAIN=$R/t/main/tools/GHOST; G=$R/geo; O=$R/out
h() { python hx.py "$@" > /dev/null 2>&1; }
case $1 in
1) # PR 54
  for g in s48_40 s48_100 s48_4m20j; do h $MAIN $G/$g.geo 1 meters audit $O/E_${g}_main.json; h $P54 $G/$g.geo 1 meters audit $O/E_${g}_p54.json sheetfault=record; done
  for g in sheet40 c_two c_nofloat se_45_0 c_base c_mag; do st=5; case $g in c_*) st=15;; esac
    h $MAIN $G/$g.geo 1 meters audit $O/FT_${g}_main.json forcetiled=both step=$st
    h $P54 $G/$g.geo 1 meters audit $O/FT_${g}_p54.json forcetiled=both step=$st
  done
  h $P54 $G/sheet40.geo 1 meters audit $O/M_sheet40_p54_p3.json degree=3 step=15
  for it in sheet40:1 sheet100:1 sheet4m20j:1 se_10_0:1 se_20_0:1 se_30_0:1 se_35_0:1 se_45_0:1 se_60_0:1 se_200_0:1 se_40_-5:1 c_base:1 c_rev:1 c_two:1 c_rot:1 c_gap:1 c_hi:1 c_lossy:1 c_mag:1 c_nofloat:1 bridge60:1 bridge600:1 tilted60:1 sc380:4.342857 r_cardface:1; do IFS=: read g f <<< "$it"
    h $P54 $G/$g.geo $f meters audit $O/a54_${g}_p54.json sheetfault=record save=$O/a54_${g}_p54.npz
  done
  ;;
2) # PR 55
  for m in separate memory disk; do h $P55 $G/sheet40.geo 1 meters audit $O/H1_sheet40_p3_$m.json degree=3 pair=$m save=$O/H1_sheet40_p3_$m.npz; done
  f=4.342857; g=$G/sc380.geo
  h $P55 $g $f meters compressed $O/L_ref_sep.json pair=separate save=$O/L_ref_sep.npz
  h $P55 $g $f meters compressed $O/L_ref_disk.json pair=disk save=$O/L_ref_disk.npz
  h $P55 $g $f meters compressed $O/L_notmp.json pair=disk tmpdir=$R/does_not_exist save=$O/L_notmp.npz
  h $P55 $g $f meters compressed $O/L_shm.json pair=disk tmpdir=/dev/shm save=$O/L_shm.npz
  for m in corrupt truncate loadmem nospace; do d=$R/tmpd/$m; mkdir -p $d; h $P55 $g $f meters compressed $O/L_${m}.json pair=disk tmpdir=$d spoolfault=$m save=$O/L_${m}.npz; done
  for m in writefail interrupt; do for a in 0 10 200; do d=$R/tmpd/$m$a; mkdir -p $d; h $P55 $g $f meters compressed $O/L_${m}$a.json pair=disk tmpdir=$d spoolfault=$m spoolafter=$a save=$O/L_${m}$a.npz; done; done
  for m in separate memory disk; do
    h $P55 $g $f meters compressed $O/L_thr4_$m.json pair=$m threads=4 save=$O/L_thr4_$m.npz
    h $P55 $g $f meters compressed $O/L_b16_$m.json pair=$m batch=16 save=$O/L_b16_$m.npz
    h $P55 $g 4.342857,4.6 meters compressed $O/L_sweep_$m.json pair=$m save=$O/L_sweep_$m.npz
  done
  for g in c_base c_mag sheet40; do h $P55 $G/$g.geo 1 meters compressed $O/pc_$g.json pair=memory paircheck=40 step=30; done
  for it in sheet40:1 se_45_0:1 c_base:1 c_two:1 c_hi:1 c_mag:1 c_lossy:1 c_rev:1 c_gap:1 bridge60:1 tilted60:1 r_cardface:1 sc380:4.342857; do IFS=: read g f <<< "$it"
    for m in memory disk separate; do h $P55 $G/$g.geo $f meters audit $O/a55_${g}_$m.json pair=$m save=$O/a55_${g}_$m.npz; done
  done
  ;;
3) # unaffected formulations and contact-fit on the updated trees
  for it in em_kite_pec_p1:3 em_kite_ibc_p1:3 em_sheet_pec_p1:3 em_sheet_only_p1:3 egg_coat:1.2 circ_mag:1.5; do IFS=: read g f <<< "$it"
    for t in p54 p55; do h $R/t/$t/tools/GHOST $G/$g.geo $f meters compressed $O/u_${g}_$t.json step=30 save=$O/u_${g}_$t.npz; done; done
  for g in bodies600 bodies100mm d_three; do for e in contact standard weighted; do h $P54 $G/$g.geo 1 meters compressed $O/c54_${g}_p54_$e.json exp=$e save=$O/c54_${g}_p54_$e.npz; done; done
  h $P55 $G/sc2180.geo 24.914286 meters audit $O/D_sc2180_disk.json pair=disk step=15 save=$O/D_sc2180_disk.npz
  ;;
esac
