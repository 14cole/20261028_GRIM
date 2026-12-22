set -eu
mkdir -p data/phy data/deep
for arm in 'stock ref' 'stock stock' 'shared both';do
  "$P" base/physics.py $arm data/phy notch shield ramp magnet backed insert islands loose
done
for k in metal pair magnet coat; do
  "$P" base/nulls.py stock "$k" stock dense data/deep
  "$P" base/nulls.py stock "$k" stock compressed data/deep
  "$P" base/nulls.py shared "$k" both compressed data/deep
done
