set -eu
for k in "$@";do
    for mode in dense compressed;do
        for arm in stock joint;do
            "$P" -B near_null.py "$k" "$arm" "$mode"
        done
    done
done
