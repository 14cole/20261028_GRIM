#!/usr/bin/env bash
set -eu
export R=$(mktemp -d "${TMPDIR:-/tmp}/mono.XXXXXXXX")
name=$1
m=standard; th=1
case "$name" in
  shell|grain) m=weighted ;;
  coatw) m=weighted; th=4 ;;
  magnet|coat) th=4 ;;
esac
for method in "$m" dense;do
    for arm in base fast;do
        G=$BASE
        if [ "$arm" = fast ];then G=$FAST;fi
        G=$G PYTHONPATH="$G:$PWD/src:$NULLS/src" "$P" src/mono_test.py "$name" "$arm" "$method" "$th"
    done
done
