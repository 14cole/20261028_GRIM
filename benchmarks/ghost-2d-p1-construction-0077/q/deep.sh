set -eu
mkdir -p data/deep
for k in metal pair magnet coat;do
    "$P" challenge/nulls.py stock "$k" stock dense data/deep
    "$P" challenge/nulls.py stock "$k" stock compressed data/deep
    "$P" challenge/nulls.py rc "$k" rc compressed data/deep
done
