set -eu
for k in "$@";do
 if test ! -e work/$k/base.json;then
    bash grid.sh "$k" base integrated
    "$P" compact.py "$k"
 else
    "$P" run.py "$k" integrated integrated
    "$P" run.py "$k" dense combined
 fi
done
