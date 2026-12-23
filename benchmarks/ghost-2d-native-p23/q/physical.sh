set -eu
mkdir -p data/phy
cases="p2_notch p3_lip p2_ramp p3_magnet p2_foil p3_insert p2_gap p3_loose"
"$P" challenge/physics.py stock ref data/phy $cases
"$P" challenge/physics.py rc candidate data/phy $cases
