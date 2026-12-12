#!/bin/bash
cd /tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad/rv
( for a in "twobody_pec 4.0" "wedge_pec 6.0" "sliver_pec 3.0" "comb_pec 3.0" "comb_pec 1.2 2"; do set -- $a; python t/audit.py /tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad/rv/dev/tools/GHOST geo/$1.geo $2 meters $3; done ) > out/auditB1.log 2> out/auditB1.err &
( for a in "kite_diel 1.2" "egg_coat2 1.5" "sheet_only 9.0" "multiscale_pec 3.0" "multiscale_pec 1.5 3"; do set -- $a; python t/audit.py /tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad/rv/dev/tools/GHOST geo/$1.geo $2 meters $3; done ) > out/auditB2.log 2> out/auditB2.err &
( for a in "kite_pec 12.0" "circ_coat 0.6" "kite_ibc 6.0" "egg_coat2 0.9 2"; do set -- $a; python t/audit.py /tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad/rv/dev/tools/GHOST geo/$1.geo $2 meters $3; done ) > out/auditB3.log 2> out/auditB3.err &
wait; echo BATCHB DONE
