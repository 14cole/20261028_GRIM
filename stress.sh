set -eu
for i in $(seq 1 300);do test -f local/wing-guard/observed.json && break; sleep 1;done
printf '%s\n' contrast40 contrast100 backed35 insert35 shift magnetP2 offsetP2 finP3 skew750 | xargs -P 2 -I% bash runs.sh % local0 dense0
