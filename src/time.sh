#!/usr/bin/env bash
set -eu
# Run after the untimed checks have finished, on an otherwise idle host.
run() {
    G="$1" PYTHONPATH="$1:$PWD/src:$NULLS/src" "$P" src/time_study.py "$2" "$3" "$4"
}
for tag in "$@";do
    case $tag in
    corner)
        G="$BASE" PYTHONPATH="$BASE:$PWD/src:$NULLS/src" "$P" src/corner.py bench ;;
    fit*)
        for i in 1 2 3;do
            case $i in
              1) modes="base half te" ;;
              2) modes="half te base" ;;
              3) modes="te base half" ;;
            esac
            for m in $modes;do run "$TRIAL" "$tag" "$m" "$i";done
        done ;;
    *)
        for i in 1 2 3 4;do
            case $i in
               1|3) run "$BASE" "$tag" base "$i"; run "$FAST" "$tag" fast "$i" ;;
               2|4) run "$FAST" "$tag" fast "$i"; run "$BASE" "$tag" base "$i" ;;
            esac
        done ;;
    esac
done
