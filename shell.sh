set -eu
for m in base radial;do "$P" -B extension.py shell "$m";done
