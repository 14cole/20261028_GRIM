#!/bin/bash
cd "$(dirname "$0")"
( ./ut13.sh main main; ./ut13.sh p67 p67; ./ut13.sh p67 p67_abs GHOST_2D_COATING_POTENTIAL=absorbing; ./ut13.sh p68 p68 ) &
( ./ut13.sh comb comb; ./ut13.sh comb comb_all GHOST_2D_COATING_POTENTIAL=absorbing GHOST_HMATRIX_PROJECTION_CHECK=1 GHOST_2D_DIRECT_FLUX=1; ./ut13.sh comb comb_abs GHOST_2D_COATING_POTENTIAL=absorbing ) &
wait; echo done > ../out/ut/alldone
