set -eu
ids=""
for n in 0 1;do
  taskset -c "$n" "$P" q/panel.py "$n" 2 compressed >logs/panel"$n" 2>&1 &
  ids="$ids $!"
done
for pid in $ids;do wait "$pid";done
