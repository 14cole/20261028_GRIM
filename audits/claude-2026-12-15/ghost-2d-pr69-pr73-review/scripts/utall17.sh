#!/bin/bash
cd "$(dirname "$0")"
( for t in main p69 p70 p71; do ./ut13.sh $t $t; done; ./ut13.sh comb comb_flags GHOST_2D_COATING_POTENTIAL=core GHOST_HMATRIX_COMPACT_SAMPLING=1 GHOST_HMATRIX_PROJECTION_CHECK=1 GHOST_2D_DIRECT_FLUX=1 ) &
( for t in p72 p73 comb; do ./ut13.sh $t $t; done; ./ut13.sh p69 p69_core GHOST_2D_COATING_POTENTIAL=core; ./ut13.sh p73 p73_compact GHOST_HMATRIX_COMPACT_SAMPLING=1 ) &
wait; echo done > ../out/ut/alldone
