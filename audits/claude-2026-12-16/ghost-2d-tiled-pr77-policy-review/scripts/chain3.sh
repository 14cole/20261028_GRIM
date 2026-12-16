cd "$(dirname "$0")"; until [ -f lt2.txt.done ]; do sleep 20; done; bash trun.sh lt3.txt 1 $1/out/t2 rq.py
