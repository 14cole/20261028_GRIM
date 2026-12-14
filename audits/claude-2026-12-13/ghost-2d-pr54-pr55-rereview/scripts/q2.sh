#!/bin/bash
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd $R/s; P55=$R/t/p55/tools/GHOST; P54=$R/t/p54/tools/GHOST; G=$R/geo; O=$R/out
h() { python hx.py "$@" > /dev/null 2>&1; }
g=$G/sc1150.geo; f=13.142857; A="profile=1 keepmesh=1 step=30"
h $P55 $g $f meters auto $O/AR_ref_sep.json $A ram=0.7 pair=separate save=$O/AR_ref_sep.npz
h $P55 $g $f meters auto $O/AR_ref_disk.json $A ram=0.7 pair=disk save=$O/AR_ref_disk.npz
h $P55 $g $f meters auto $O/AR_ref_mem.json $A ram=0.7 pair=memory save=$O/AR_ref_mem.npz
for m in corrupt truncate loadmem nospace; do d=$R/tmpd/ar_$m; mkdir -p $d; h $P55 $g $f meters auto $O/AR_$m.json $A ram=0.7 pair=disk tmpdir=$d spoolfault=$m save=$O/AR_$m.npz; done
for m in writefail interrupt; do d=$R/tmpd/ar_$m; mkdir -p $d; h $P55 $g $f meters auto $O/AR_$m.json $A ram=0.7 pair=disk tmpdir=$d spoolfault=$m spoolafter=10 save=$O/AR_$m.npz; done
for v in 0.6 0.5 0.45 0.4 0.35 0.3; do for m in memory disk separate; do h $P55 $g $f meters auto $O/AD_ram${v}_$m.json $A ram=$v pair=$m save=$O/AD_ram${v}_$m.npz; done; done
# PR 54 automatic recovery after a failed correction
h $P54 $G/c_base.geo 1 meters auto $O/AS_cbase_ok.json $A ram=0.7 save=$O/AS_cbase_ok.npz
for m in nocorr nan wrongsign; do h $P54 $G/c_base.geo 1 meters auto $O/AS_cbase_$m.json $A ram=0.7 sheetfault=$m save=$O/AS_cbase_$m.npz; done
h $P54 $G/c_base.geo 1 meters dense $O/AS_cbase_dense.json step=30 save=$O/AS_cbase_dense.npz
# true nested dielectric (TYPE 5 clockwise core)
for e in standard contact weighted both; do h $P54 $G/n5_cw_m9.geo 1 meters audit $O/c54_n5_p54_$e.json exp=$e; done
h $R/t/main/tools/GHOST $G/n5_cw_m9.geo 1 meters audit $O/c54_n5_main_standard.json exp=standard
h $R/t/main/tools/GHOST $G/n5_cw_m9.geo 1 meters audit $O/c54_n5_main_contact.json exp=contact
