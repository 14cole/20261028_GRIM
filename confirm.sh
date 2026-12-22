set -eu
for k in extreme contrast100 ecc; do
    "$P" run.py "$k" scoped calibrated
    "$P" run.py "$k" scopedoff untouched
done
"$P" run.py fansmall scopedoff lean
