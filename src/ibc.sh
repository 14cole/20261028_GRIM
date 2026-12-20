#!/usr/bin/env bash
set -eu
for a in main smart fault;do
  root=$X
  args=()
  if [ "$a" = main ];then root=$BASE;fi
  if [ "$a" = fault ];then args=(fail=2.0);fi
  bash src/timed.sh "$root" ibc "ibc-$a" 1,2,3,4,42 6.2 auto 4 "${args[@]}"
done
