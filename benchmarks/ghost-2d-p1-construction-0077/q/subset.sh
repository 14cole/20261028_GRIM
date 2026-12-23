set -eu
for i in 0 1 2 3; do
 taskset -c "$i" "$P" q/subset.py "$i" >logs/subset$i 2>&1 &
done
wait
