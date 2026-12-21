set -eu
for i in $(seq 1 240);do test -e data/loose/dense0.json && test -e data/bridge/dense0.json && break; sleep 1;done
date -u
"$P" -B times.py 0 0 > lane0.log 2>&1 &
a=$!
"$P" -B times.py 2 1 > lane1.log 2>&1 &
b=$!
wait "$a"
wait "$b"
wc -l lane?.log;date -u
