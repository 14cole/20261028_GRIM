#!/bin/bash
# PR 54 contact-mode fit tolerance on dielectric-only bodies; unaffected formulations
cd SCRATCH/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for g in bodies600 bodies100mm d_three d_unequal d_nested k_3 s4_6e-4 r_far r_slab0; do
  for t in main p54; do for e in contact standard weighted both; do
    python hx.py WORK/$t/tools/GHOST SCRATCH/geo/$g.geo 1 meters audit SCRATCH/out/c54_${g}_${t}_$e.json exp=$e save=SCRATCH/out/c54_${g}_${t}_$e.npz > /dev/null 2>&1; done; done; done
for it in em_kite_pec_p1:3 em_kite_ibc_p1:3 em_sheet_pec_p1:3 em_sheet_only_p1:3 egg_coat:1.2 circ_mag:1.5; do IFS=: read g f <<< "$it"
  for t in main p54 p55; do python hx.py WORK/$t/tools/GHOST SCRATCH/geo/$g.geo $f meters audit SCRATCH/out/u_${g}_$t.json step=30 save=SCRATCH/out/u_${g}_$t.npz > /dev/null 2>&1; done; done
for t in main p54; do GHOST_HMATRIX_COATING_ACCURACY=tight python hx.py WORK/$t/tools/GHOST SCRATCH/geo/egg_coat.geo 1.2 meters audit SCRATCH/out/u_egg_tight_$t.json step=30 save=SCRATCH/out/u_egg_tight_$t.npz > /dev/null 2>&1; done
