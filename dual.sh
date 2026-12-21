set -eu
for k in "$@";do
 for a in base radial joint dual together dense;do
   "$P" -B compare.py "$k" "$a" "$a"
 done
done
