#!/bin/bash
S=/tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad
python q3_cost.py $S/m42 geo/f2_fin.geo 20 fin20 3:w40,1:w160
python q3_cost.py $S/m42 geo/f2_fin.geo 20 fin20 1:w5,1:w10,1:w20,1:w40,1:w80,2:w3,2:w5,2:w10,2:w20,2:w40,3:w3,3:w5,3:w10,3:w20
python q3_cost.py $S/m42 geo/f2_fin.geo 20 fin20 1:w20:g0,1:w80:g0,2:w10:g0,2:w20:g0,3:w10:g0,3:w20:g0
python q3_cost.py $S/m42 geo/f1_coated.geo 10 circ10 1:p1,2:p1,3:p1,1:p2,1:p4
