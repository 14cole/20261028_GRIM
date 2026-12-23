set -eu
for k in notch insert; do
 d="data/compat/$k"
 mkdir -p "$d"
 for mode in scalar flags python;do
   "$P" q/fallback.py rc "$k" 0 "$d" "$mode" compressed 1 3 global
   echo "$mode" "$k" OK
 done
done
