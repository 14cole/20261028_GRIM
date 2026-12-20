set -eu
export PYTHONPATH="$G:$A/src"
printf '%s\n' petal_850_{752,760,768,784,800} weak_850_{768,772,776,780,800,816} split_850_800 twins_730_704 ferrite_850_736 gap_970_800 petal_1360_784 | xargs -P2 -n1 "$P" src/width.py
