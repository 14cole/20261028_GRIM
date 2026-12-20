set -eu
export PYTHONPATH="$G:$A/src"
for w in 2 8 16;do
    for name in weak_850_780 petal_850_752 ferrite_850_736; do
        "$P" src/width.py "$name" "$w"
    done
done
