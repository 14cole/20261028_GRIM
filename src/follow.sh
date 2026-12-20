#!/usr/bin/env bash
set -eu
# Repeat the control alone. The first control overlapped accuracy jobs.
bash src/timed.sh "$BASE" pair pair-main2 2,4,6,8,39,40 6.4 auto 4
# Adversarial all-row checks of polarization and row-only variants.
export G="$Q" PYTHONPATH="$Q:$PWD/src"
"$P" -B src/cases.py audit 'q400 q100 dual s33 warm tilt degree2 c768' 'dense P Q' 3
"$P" -B src/cases.py audit 'big' 'dense P Q R' 1
