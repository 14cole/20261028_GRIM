set -eu
for k in "$@";do
    "$P" run.py "$k" cached cached
done
