#!/usr/bin/env bash
set -eu
for n in 1 2 3; do
    if [ "$n" = 2 ];then "$P" src/time_study.py fit736 half "$((n+3))";fi
    "$P" src/target.py grain 736 0 "$n"
    if [ "$n" != 2 ];then "$P" src/time_study.py fit736 half "$((n+3))";fi
done
