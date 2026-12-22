set -eu
for k in "$@"; do
    bash grid.sh "$k" base together light
    "$P" compact.py "$k"
done
