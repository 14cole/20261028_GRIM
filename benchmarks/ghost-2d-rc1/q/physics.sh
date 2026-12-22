set -eu
mkdir -p data/phy data/deep
cases='notch shield ramp magnet backed insert islands loose'
"$P" challenge/physics.py stock ref data/phy $cases
"$P" challenge/physics.py rc candidate data/phy $cases
for k in metal pair magnet coat;do
    "$P" challenge/nulls.py stock "$k" stock dense data/deep
    "$P" challenge/nulls.py rc "$k" rc compressed data/deep
done
