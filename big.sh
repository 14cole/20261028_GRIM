set -eu
SPLIT=1 "$P" trial57.py skew3750 pow pow0
CAPTURES="$PWD/work" "$P" audit.py skew3750 pow0
