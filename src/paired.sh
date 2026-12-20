#!/usr/bin/env bash
# Both trees must be disposable and free of concurrent jobs.
set -eu
measure(){
    local trial=$1 mode=$2 name=$3 f=$4 cap=$5 root=$BASE
    if [ "$mode" = smart ]; then root=$X; fi
    bash src/timed.sh "$root" "$name" "$name-$mode$trial" "$f" "$cap" auto 4
}
for m in main smart; do measure "" "$m" pair 2,4,6,8,39,40 6.4; done
for m in smart main; do measure "" "$m" magnet 2,4,6,8,47,48 8.5; done
