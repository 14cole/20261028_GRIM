#!/bin/bash
set -eu
trial(){
  bash src/timed.sh "$BASE" "$1" "$2-$3$4" "$5" "$6" auto 4 trial="$3"
}
for arm in control trim pad; do
  trial magnet roomy "$arm" 1 1,2,3,4,5,6,7,8,9,10 6
done
for arm in pad trim control; do
  trial magnet roomy "$arm" 2 1,2,3,4,5,6,7,8,9,10 6
done
for arm in control trim; do
  trial magnet tight "$arm" 1 1,2,3,4,5,6,7,8,9,10 4.3
done
for arm in pad control; do
  trial pair pair "$arm" 1 1,3,5,7,8 6
done
for arm in control pad; do
  trial ibc ibc "$arm" 1 1,2,3,4,5,6 6
done
