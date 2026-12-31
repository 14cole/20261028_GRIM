#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bash ../../PO_REVIEW_9/R1/build.sh "$1"
g++ -O3 -march=native -std=c++17 -fPIC -shared ../../PO_REVIEW_14/R5/inside.cpp -o "$1/inside.so"
