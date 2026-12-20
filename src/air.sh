#!/usr/bin/env bash
set -eu
bash src/timed.sh "$BASE" foil air-two 1,2,3,4,5,6,7,8,9,10 13.68 2 4
bash src/timed.sh "$BASE" foil air-main 1,2,3,4,5,6,7,8,9,10 13.68 auto 4
bash src/timed.sh "$X" foil air-smart 1,2,3,4,5,6,7,8,9,10 13.68 auto 4
