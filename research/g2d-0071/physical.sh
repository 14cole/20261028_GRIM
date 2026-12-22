set -eu
cases="notch shield ramp magnet backed insert islands loose"
mkdir -p data/phy data/deep
"$P" base/physics.py stock ref data/phy $cases
for arm in native guard; do
    mkdir -p data/phy-$arm data/deep-$arm
    cp data/phy/*.npy data/phy-$arm/
    "$P" base/physics.py "$arm" both data/phy-$arm $cases
done
for k in metal pair magnet coat;do
    "$P" base/nulls.py stock "$k" stock dense data/deep
    for arm in native guard; do
        mkdir -p data/deep-$arm/"$k"
        cp data/deep/"$k"/stockdense.npy data/deep-$arm/"$k"/
        "$P" base/nulls.py "$arm" "$k" both compressed data/deep-$arm
    done
done
