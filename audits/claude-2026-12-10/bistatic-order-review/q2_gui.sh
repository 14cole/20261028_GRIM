#!/bin/bash
S=/tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad
G() { python q2_gui.py $S/m42 "$@" 2>&1 | grep -v "^exports\|^meta" | cut -c1-1300; }
G geo/f2_fin.geo "6, 8, 10" single 3 ppw:20 results/gui/p3_ppw20
G geo/f2_fin.geo "6, 8, 10" single 3 geometry results/gui/p3_geoN
G geo/f2_fin.geo "6, 8, 10" single 2 ppp:40 results/gui/p2_ppp40
G geo/f2_fin.geo "6, 8, 10" single 3 ppp:6 results/gui/p3_ppp6_floor_on
G geo/f2_fin.geo "6, 8, 10" single 3 ppp:6 results/gui/p3_ppp6_floor_off floor_off
G geo/f2_fin.geo "6, 8, 10" single 1 ppw:20 results/gui/p1_ppw20
G geo/f2_fin.geo "8" check 2 geometry results/gui/check_p2
for u in u_sheet_pec u_thin_pec u_thin u_sheet u_pec; do for p in 1 2 3; do G geo/$u.geo "3" single $p geometry results/gui/${u}_p$p; done; done
