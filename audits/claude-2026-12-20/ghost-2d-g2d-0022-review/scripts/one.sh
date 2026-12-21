#!/bin/bash
# one.sh TREE ARM SEED CASE [VAR=VAL ...]
cd $S/r38; tree=$1; arm=$2; seed=$3; c=$4; shift 4
env "$@" ARM=$arm SEED=$seed python3 -B s/aud3.py t/$tree sx ob/res.jsonl compressed $c >> ob/log.txt 2>> ob/err.txt || echo "FAIL $tree $arm $seed $c $*" >> ob/log.txt
