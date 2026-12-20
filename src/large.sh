#!/usr/bin/env bash
set -eu
mkdir -p mono time
export R=$(mktemp -d)
for name in "${@:2}"; do
    t=1
    if [[ "$name" == magnet ]];then t=4;fi
    solve(){
        export G="$BASE"
        if [[ "$1" == fast ]];then G="$FAST";fi
        export PYTHONPATH="$G:$N/src:$B/src"
        "$P" src/large.py "$name" "$1" "$2" "$t" "$3"
    }
    case "$1" in
        audit) for method in standard dense;do for arm in base fast;do solve "$arm" "$method" audit;done;done;;
        time) for i in 1 2 3 4;do
                order='base fast'
                if [[ $i == 2 || $i == 4 ]];then order='fast base';fi
                for arm in $order;do solve "$arm" standard "$i";done
            done;;
        *) exit 2;;
    esac
done
