#!/bin/sh
# VOLUME is the frontier-review-followup volume/ study at 372d59b, also
# archived under p3/volume_source in the 0348727 transmission-placement review.
set -eu
cd "$(dirname "$0")"
VOLUME=${VOLUME:-"$PWD/volume"}
py=${FEM_PYTHON:-python}
for spec in '10 7' '15 9'; do
    set -- $spec
    out=results/volume-"$1"
    if ! test -f "$out.npz";then
        "$py" "$VOLUME/solve.py" offset-48.geo 7.3 4 "$1" "$2" "$out" --max-dofs 180000
    fi
done
