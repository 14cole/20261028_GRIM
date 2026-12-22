set -eu
for key in "$@";do
    for token in 1base 1fast 2fast 2base 3base 3fast;do
        "$P" normrun.py "$key" "time$token"
    done
done
