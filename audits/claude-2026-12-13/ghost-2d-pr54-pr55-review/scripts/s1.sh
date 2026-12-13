#!/bin/bash
# PR 54 on mixed sheet cases: main vs PR 54, dense LU on the same mesh, 72 angles
cd SCRATCH/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for it in sheet40:1 sheet100:1 sheet4m20j:1 se_10_0:1 se_20_0:1 se_30_0:1 se_35_0:1 se_45_0:1 se_60_0:1 se_200_0:1 se_40_-5:1 c_base:1 c_rev:1 c_two:1 c_rot:1 c_gap:1 c_hi:1 c_lossy:1 c_mag:1 c_nofloat:1 bridge60:1 bridge600:1 tilted60:1 sc380:4.342857 r_cardface:1 em_circ_sheet_p1:3 em_mixed2_p1:3; do IFS=: read g f <<< "$it"
  python hx.py WORK/main/tools/GHOST SCRATCH/geo/$g.geo $f meters audit SCRATCH/out/a54_${g}_main.json > /dev/null 2>&1
  python hx.py WORK/p54/tools/GHOST SCRATCH/geo/$g.geo $f meters audit SCRATCH/out/a54_${g}_p54.json sheetfault=record > /dev/null 2>&1; done
