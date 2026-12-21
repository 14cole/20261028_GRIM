set -eu
key=$1
cpu=$2
where="data/$key"
for label in select0 weighted0; do
    test ! -e "$where/$label.json"
    if [ "$label" = select0 ];then taskset -c "$cpu" "$P" -B prefit.py "$key" 0 "$where" "$label" >"$where/$label.log" 2>&1
    else taskset -c "$cpu" "$P" -B trial.py "$key" weighted 0 "$where" "$label" >"$where/$label.log" 2>&1;fi
    tail -n1 "$where/$label.log"
done
taskset -c "$cpu" "$P" -B trial.py "$key" dense 0 "$where" dense1
