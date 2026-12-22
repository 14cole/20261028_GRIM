set -eu
for m in old pow;do
    "$P" trial57.py extreme "$m" "${m}$1" "$1"
done
