set -eu
for i in 0 1 2 3; do
 taskset -c "$i" "$P" q/timing.py "$i" >logs/timing$i 2>&1 &
done
wait
