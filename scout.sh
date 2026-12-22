set -eu
for m in "$@";do
 "$P" trial57.py contrast100 "$m" "${m}2" 2
done
