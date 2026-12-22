set -eu
caseid=$1
shift
for arm in "$@"; do
    "$P" run.py "$caseid" "$arm" "$arm"
done
"$P" run.py "$caseid" dense dense
