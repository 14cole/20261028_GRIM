set -eu
"$P" physics.py series
for k in weak stack ecc fansmall;do
    for a in dense base integrated;do if test -f results/physics-"$k"-"$a".json;then continue;fi; "$P" physics.py "$k" "$a";done
done
"$P" physics.py fansmall light
