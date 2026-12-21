#!/bin/bash
# one.sh TREE TAG CASE MODE CAUSE TRIGGER [FREQS] [VAR=VAL...]
cd $S/r42; t=$1; shift; envs=(); args=()
for a in "$@"; do case $a in *=*) envs+=("$a");; *) args+=("$a");; esac; done
env "${envs[@]}" python3 -B s/probe.py t/$t $S/r38/sx o/res.jsonl "${args[@]}" >> o/log.txt 2>> o/err.txt || echo "FAIL $t $*" >> o/log.txt
