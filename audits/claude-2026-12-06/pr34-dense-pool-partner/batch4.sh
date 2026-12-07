#!/bin/bash
# Added after the certified result: Automatic backend uncertified (roomy), and a repeat of the certified roomy pair.
A=$(cd "$(dirname "$0")" && pwd)
FREQS=11,12.5,14,15,16,17 EXTRA="--mode automatic" $A/run_matrix.sh pr34.recovery.11.6.auto mainb5.recovery.11.6.auto
FREQS=9,10,11,12,14 EXTRA="--mode automatic --certified" $A/run_matrix.sh pr34.recovery.5.5.cert2 mainb5.recovery.5.5.cert2
