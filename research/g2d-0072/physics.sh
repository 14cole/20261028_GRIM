set -eu
mkdir -p data/phy data/deep
cases='notch shield ramp magnet backed insert islands loose'
"$P" jury/physics.py stock ref data/phy $cases
"$P" jury/physics.py combined both data/phy $cases
for k in metal pair magnet coat;do
    "$P" jury/nulls.py stock "$k" stock dense data/deep
    "$P" jury/nulls.py combined "$k" both compressed data/deep
done
