set -eu
for k in cyl384 cyl768;do
 for m in base lean adj dense;do "$P" -B physical.py "$k" "$m";done
done
for k in ramp fansmall;do
 for m in dense base dual together;do "$P" -B physical.py "$k" "$m";done
done
for k in notch magnet;do
 for m in dense base lean adj;do "$P" -B physical.py "$k" "$m";done
done
