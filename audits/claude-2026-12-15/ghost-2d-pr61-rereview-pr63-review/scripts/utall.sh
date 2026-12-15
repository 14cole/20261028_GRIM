#!/bin/bash
cd SCRATCH/s
( ./ut13.sh p61 p61; ./ut13.sh p61 p61_direct GHOST_2D_DIRECT_FLUX=1 ) &
( ./ut13.sh p63 p63; ./ut13.sh p63 p63_proj GHOST_HMATRIX_PROJECTION_CHECK=1 ) &
( ./ut13.sh comb comb_plain; ./ut13.sh comb comb_both GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1 ) &
wait; echo done > SCRATCH/out/ut/alldone
