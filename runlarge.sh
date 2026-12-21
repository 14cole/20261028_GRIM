set -e
for i in $(seq 1 120);do
 if [ -f data/skew750/dense0.json ] && [ -f data/finP3/dense0.json ];then break;fi
 sleep 2
done
date -u
taskset -c 1 "$P" -B transfer.py guard >large-g.log 2>&1 &
a=$!
taskset -c 3 "$P" -B transfer.py tenth >large-t.log 2>&1 &
b=$!
wait "$a";wait "$b"
date -u
