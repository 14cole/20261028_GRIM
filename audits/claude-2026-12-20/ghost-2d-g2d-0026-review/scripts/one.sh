#!/bin/bash
# one.sh LABEL ARM SEED CASE [VAR=VAL ...]   labels: I, S (F with CUTOFF=1e-14), M (S with FITTOL=1e-13), A, AZ
cd $S/r41; lab=$1; arm=$2; seed=$3; c=$4; shift 4
env "$@" LABEL=$lab ARM=$arm SEED=$seed python3 -B s/aud5.py $S/r38/t/q $S/r38/sx o/${OUTF:-res}.jsonl compressed $c >> o/log.txt 2>> o/err.txt || echo "FAIL $lab $seed $c $*" >> o/log.txt
