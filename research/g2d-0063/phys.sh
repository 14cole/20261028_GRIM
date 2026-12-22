set -eu
mkdir -p phy deep
"$P" base/physics.py tools/GHOST ref phy notch shield ramp magnet backed insert islands loose
"$P" base/physics.py final/candidate both phy notch shield ramp magnet backed insert islands loose
for k in metal pair magnet coat; do
 "$P" base/nulls.py tools/GHOST "$k" stock dense deep
 "$P" base/nulls.py final/candidate "$k" both compressed deep
done
