set -eu
export G=$BASE PYTHONPATH=$BASE:$PWD/src:$NULLS/src
printf '%s\n' '704 1 1.55 1' '512 1 1.55 1' '928 1 1.55 1' '352 2 1.55 1' '704 1 0.90 1' '704 1 2.10 1' '704 1 1.55 4'|xargs -P2 -n4 sh -ec 'tmp=$(mktemp -d); "$P" src/coating.py "$tmp" "$0" "$1" "$2" "$3"'
