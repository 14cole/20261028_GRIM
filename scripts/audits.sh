# Run with bash from the root of K, in a clean scratch tree.
set -eu
audit() {
    case_name=$1
    spec=$2
    shift 2
    ref=$(mktemp -d)
    for mode in "$@";do
        if [ "$mode" = dense ];then source src/env.sh "$B";arm=dense;else source src/env.sh "$X";arm=W;fi
        if [ "$mode" = stock ] || [ "$mode" = reject ];then
            "$P" -B "$D/scripts/compare_mode.py" "$spec" "$mode" audit "$ref"
        else
            "$P" -B "$D/scripts/multilist.py" "$spec" "$arm" "$mode" audit "$ref"
        fi > "$D/raw/$case_name-$mode.json"
    done
}
audit grain 300,12,grain,1,777,1,1,auto dense plain two three single four lowram cancel crc holdout entrycap
audit petal 272,24,petal,1.2,1277,1,1,auto dense plain two
audit oval 304,18,oval,0.8,1777,1,1,auto dense plain two
audit dual 288,8,dual,1,1024,1,1,auto dense plain two
audit lossy 160,14,lossy,1,512,2,1,auto dense plain two
audit circle 384,100,circle,1,270,1,1,auto dense plain two
audit recover 300,12,grain,1,777,1,1,auto dense stock reject
audit medium 500,12,grain,1,777,1,1,auto dense plain two reject
