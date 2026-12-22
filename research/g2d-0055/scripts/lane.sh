cd "$(dirname "$0")"; SPLIT=1 OPENBLAS_NUM_THREADS=1 GHOST_ROOT=$PWD/$1 timeout 900 ./venv/bin/python sum.py compressed $2:1 2>/dev/null | tail -1 >> split.jsonl
