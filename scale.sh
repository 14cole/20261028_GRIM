set -eu
function scale_check() {
    local lane="$1" name="$2" arm
    shift 2
    for arm in "$@"; do
        taskset -c "$lane" "$P" -B scale.py "$name" compressed "$arm" "$arm"
    done
    taskset -c "$lane" "$P" -B scale.py "$name" reference base ref
}
scale_check 0 largemagnet base radial >largemagnet.log 2>&1 & one=$!
scale_check 3 largebacked radial base >largebacked.log 2>&1 & two=$!
scale_check 4 largeloose base radial >largeloose.log 2>&1 & three=$!
wait "$one"
wait "$two"
wait "$three"
