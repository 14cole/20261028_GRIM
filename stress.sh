set -eu
for k in "$@";do
    for t in 0 1 2; do
        "$P" run.py "$k" guard g"$t" "$t" 1
    done
    "$P" run.py "$k" guard parallel 0 2
    "$P" run.py "$k" dense validation
done
