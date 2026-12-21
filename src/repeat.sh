set -eu
for arm in control pad;do
  bash src/timed.sh "$BASE" pair "pair-${arm}2" 1,3,5,7,8 6 auto 4 trial="$arm"
done
for arm in trim control;do
  bash src/timed.sh "$BASE" magnet "tight-${arm}2" 1,2,3,4,5,6,7,8,9,10 4.3 auto 4 trial="$arm"
done
