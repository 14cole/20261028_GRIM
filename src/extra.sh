# Held-out contrasts. Run only after other processes finish.
set -eu
G="$FUNDED" bash src/run.sh normal normal-fund1 auto
G="$BASE" bash src/run.sh normal normal-main1 auto
G="$CANDIDATE" bash src/run.sh normal normal-together auto
export PYTHONPATH="$BASE:$PWD/src"
"$P" -B src/run.py type4_pec_backed_coating coat-main1 9,1,3,2,1.5,5,7 3.45 auto 4
G="$CANDIDATE" PYTHONPATH="$CANDIDATE:$PWD/src" "$P" -B src/run.py type4_pec_backed_coating coat-together 9,1,3,2,1.5,5,7 3.45 auto 4
G="$FUNDED" PYTHONPATH="$FUNDED:$PWD/src" "$P" -B src/run.py type4_pec_backed_coating coat-fund1 9,1,3,2,1.5,5,7 3.45 auto 4
