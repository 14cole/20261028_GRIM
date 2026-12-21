set -eu
# Original pair is diagnostic only. Independent timings follow on two shorter cases.
function timing() {
    local k=$1 lane=$2
    while ! test -f "work/$k/base.wall" || ! test -f "work/$k/radial.wall";do sleep 3;done
    "$P" -B pairs.py "$k" "$lane" 1 3
}
timing shield15 0 >timing0.log 2>&1 & a=$!
timing cards 3 >timing3.log 2>&1 & b=$!
wait "$a"
wait "$b"
