#!/bin/bash
cd "$(dirname "$0")"
( for t in main p74 p75; do ./ut13.sh $t $t; done; ./ut13.sh comb comb_flags GHOST_2D_COATING_POTENTIAL=core GHOST_HMATRIX_COMPACT_SAMPLING=1 GHOST_HMATRIX_PROJECTION_CHECK=1 GHOST_2D_DIRECT_FLUX=1 ) &
( for t in p76 comb; do ./ut13.sh $t $t; done; ./ut13.sh p74 p74_core GHOST_2D_COATING_POTENTIAL=core; ./ut13.sh comb comb_absorbing GHOST_2D_COATING_POTENTIAL=absorbing ) &
wait; echo done > ../out/ut/alldone
