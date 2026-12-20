set -eu
for trial in w h q t lu;do
 test -e extra/"$1"-"$2"-"$trial".npz || "$P" src/followup.py "$1" "$2" "$trial"
done
