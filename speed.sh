set -eu
id=$1;shift
for tuple in "$@"; do
    tag=${tuple%%:*}
    group=${tuple#*:}
    for arm in $group; do
        "$P" run.py "$id" "$arm" "time${tag}${arm}"
    done
done
