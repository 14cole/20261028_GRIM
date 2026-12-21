#!/bin/bash
S=$(cd "$(dirname "$0")/.." && pwd); cd $S/o
$S/s/prodbatch.sh prod-remedy.jsonl 20 "main 8192 nocb drain" "main 8192 cb drain" "main 8192 nocb nullq" "main 4096 nocb drain"
$S/s/prodbatch.sh prod-events.jsonl 15 "main 8192 cbraise stock" "main 8192 cbraise drain" "main 8192 cancel stock" "main 8192 cancel drain" "main 8192 kill stock" "main 8192 kill drain" "main 8192 holdparent stock 1.0" "main 8192 holdparent drain 1.0" "main 0 holdparent stock 1.0"
P=1 $S/s/prodbatch.sh prod-alone.jsonl 20 "main 8192 nocb stock"
