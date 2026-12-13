#!/bin/bash
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for g in k_3 k_5 k_6 k_8 k_4rot90 k_4noshift k_4thin k_4tiny k_2long k_3long k_4sq; do for e in standard contact; do
  python hx.py NEW/tools/GHOST WORK/geo/$g.geo 1 meters compressed WORK/out/adv_${g}_$e.json exp=$e step=30 > /dev/null 2>&1; done
  python hx.py OLD/tools/GHOST WORK/geo/$g.geo 1 meters compressed WORK/out/adv_${g}_oldcontact.json exp=contact step=30 > /dev/null 2>&1; done
for g in slab0 slab7 slab45 slabtiny slabwide slab4 wedge hug lens thin pecpair ibcpair cardface far single; do
  python hx.py NEW/tools/GHOST WORK/geo/r_$g.geo 1 meters audit WORK/out/rob_${g}_contact.json exp=contact step=30 > /dev/null 2>&1; done
