#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1/enhanced"
g++ -std=c++17 -O3 -march=native -fPIC -shared "$here/panels.cpp" -o "$1/panels.so"
g++ -std=c++17 -O3 -march=native -fPIC -shared "$here/enhanced.cpp" -o "$1/enhanced/panels.so"
