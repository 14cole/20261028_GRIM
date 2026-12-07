#!/bin/bash
# Follow-up runs (added after the first batch; see REPORT for which were in the plan).  usage: S=<scratch> ./batch2.sh
A=$(cd "$(dirname "$0")" && pwd)
$A/run_matrix.sh pr34.recovery.9.9.2 mainb5.recovery.9.9.2 pr34.recovery.10.5.2 mainb5.recovery.10.5.2
FREQS=12.5,14,15,16,17,18 $A/run_matrix.sh mainb5.memory.9.9.6f pr34.memory.9.9.6f pr34.memory.10.5.6f mainb5.memory.10.5.6f
WORKERS=4 $A/run_matrix.sh mainb5.recovery.12.7.w4 pr34.recovery.12.7.w4 pr34.recovery.13.3.w4 mainb5.recovery.13.3.w4
