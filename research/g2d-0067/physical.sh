set -eu
mkdir -p phy deep
"$P" base/physics.py stock ref phy notch shield ramp magnet backed insert islands loose
"$P" base/physics.py shared both phy notch shield ramp magnet backed insert islands loose
for k in metal pair magnet coat; do
 "$P" base/nulls.py stock "$k" stock dense deep
 "$P" base/nulls.py shared "$k" both compressed deep
done
