set -eu
for k in ramp strips;do
 for m in joint dual together; do "$P" -B compare.py "$k" "$m" "$m";done
 "$P" -B compare.py "$k" dense newref
done
"$P" -B timings.py share ramp smallcards strips freshstrips
