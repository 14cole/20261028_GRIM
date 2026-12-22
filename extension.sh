set -eu
for k in contrast100 ecc extreme;do
    for t in 2 0 1;do "$P" run.py "$k" quarter q"$t" "$t"; done
    "$P" run.py "$k" dense quarterref
done
