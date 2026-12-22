set -eu
for key in "$@";do
    for j in 1 2 3;do
        if test "$j" = 2;then modes="pow old";else modes="old pow";fi
        for mode in $modes;do
            "$P" trial57.py "$key" "$mode" "time$j$mode" 2
        done
    done
done
