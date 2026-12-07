#!/bin/bash
# Certified sweep, automatic backend, five frequencies.  usage: S=<scratch> ./batch3.sh
A=$(cd "$(dirname "$0")" && pwd)
FREQS=9,10,11,12,14 EXTRA="--mode automatic --certified" $A/run_matrix.sh mainb5.recovery.5.2.cert pr34.recovery.5.2.cert pr34.recovery.5.5.cert mainb5.recovery.5.5.cert
