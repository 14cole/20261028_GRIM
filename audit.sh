set -eu
for k in "$@"; do
    arms='base lean adj'
    case "$k" in
        ramp|strips|smallcards|freshstrips) arms="$arms fuse radial combo";;
    esac
    for a in $arms dense; do
        "$P" -B compare.py "$k" "$a" "$a"
    done
done
