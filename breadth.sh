set -eu
for key in "$@"; do
  bash grid.sh "$key" base rows
  "$P" compact.py "$key"
done
