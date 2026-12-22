set -eu
lane=$1
case "$lane" in
0) shape=duet;;
1) shape=mantle;;
*) exit 2;;
esac
taskset -c "$lane" "$P" q/range.py "$shape" >logs/"$shape" 2>&1
taskset -c "$lane" "$P" q/panel.py "$lane" 2 automatic >logs/auto"$lane" 2>&1
