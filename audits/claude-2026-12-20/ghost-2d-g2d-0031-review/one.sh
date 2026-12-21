#!/bin/bash
# one.sh TREE TAG CASE MODE CAUSE TRIGGER [FREQS] [VAR=VAL...]   TREE: k (two overlays), b (earlier guard), g (stream patch)
cd $S/r44; t=$1; shift; envs=(); args=()
for a in "$@"; do case $a in *=*) envs+=("$a");; *) args+=("$a");; esac; done
case $t in g) tr=$S/r44/t/g;; *) tr=$S/r42/t/$t;; esac
env "${envs[@]}" python3 -B s/probe2.py $tr $S/r38/sx o/res.jsonl "${args[@]}" >> o/log.txt 2>> o/err.txt || echo "FAIL $t $*" >> o/log.txt
