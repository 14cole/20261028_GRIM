#!/bin/bash
cd $S/r40; tree=$1; arm=$2; seed=$3; c=$4; shift 4
env "$@" ARM=$arm SEED=$seed python3 -B s/aud4.py $S/r38/t/$tree $S/r38/sx oc/res.jsonl compressed $c >> oc/log.txt 2>> oc/err.txt || echo "FAIL $tree $arm $seed $c $*" >> oc/log.txt
