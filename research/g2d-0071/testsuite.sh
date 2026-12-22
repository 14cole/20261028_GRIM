set -eu
for arm in stock native guard;do
    kind=both
    if [ "$arm" = stock ]; then kind=stock; fi
    "$P" base/suite.py "$arm" "$kind" >"logs/test-$arm" 2>&1
done
