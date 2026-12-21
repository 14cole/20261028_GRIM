#!/bin/bash
# one.sh LABEL ARM SEED CASE [VAR=VAL ...]
cd $S/r43; lab=$1; arm=$2; seed=$3; c=$4; shift 4
env "$@" LABEL=$lab ARM=$arm SEED=$seed python3 -B s/aud6.py $S/r40/t/x $S/r38/sx o/row.jsonl compressed $c >> o/rowlog.txt 2>> o/rowerr.txt || echo "FAIL $lab $seed $c $*" >> o/rowlog.txt
