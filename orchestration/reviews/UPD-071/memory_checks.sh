#!/bin/bash
# UPD-071: the C code of the fast multipole method with the compiler's memory checks, on bodies that its author didn't pick.
#
#     memory_checks.sh CHECKOUT FOLDER [address|thread] [arguments for against_dense.py after the checkout]
#
# Copies the checkout to FOLDER (which must not exist), builds the three libraries there with gcc's checks for reads and writes outside of
# arrays, use after free and undefined behavior ("address"), or for two threads that touch the same value ("thread"), and solves the bodies of
# against_dense.py with them. A finding ends the process with a report; "no answer at all" then names the bodies. PYTHON is the interpreter.
set -e
checkout=$1; folder=$2; kind=${3:-address}; shift 3 || shift $#
here=$(cd "$(dirname "$0")" && pwd); python=${PYTHON:-python3}
[ -e "$folder" ] && { echo "$folder exists already"; exit 2; }
mkdir -p "$folder/tree"; (cd "$checkout" && git archive HEAD | tar -x -C "$(cd "$folder/tree" && pwd)")
native=$folder/tree/tools/GHOST/ghost_backend/twod/assembly/native
if [ "$kind" = thread ]; then flags="-fsanitize=thread"; early=$(gcc -print-file-name=libtsan.so)
else flags="-fsanitize=address,undefined -fno-sanitize-recover=undefined"; early="$(gcc -print-file-name=libasan.so):$(gcc -print-file-name=libubsan.so)"; fi
for name in passes nearfield inverse; do
    tr -d '\r' < "$native/fmm_$name.c" > "$folder/fmm_$name.c"
    gcc -O1 -g -std=c99 -ffp-contract=off -fno-omit-frame-pointer $flags -shared -fPIC -I"$native" "$folder/fmm_$name.c" -o "$native/libghost_fmm_$name.so" -lm -pthread
done
export ASAN_OPTIONS=detect_leaks=0:halt_on_error=1:allocator_may_return_null=1:log_path=$(cd "$folder" && pwd)/report UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1:log_path=$(cd "$folder" && pwd)/report
export TSAN_OPTIONS=halt_on_error=0:report_signal_unsafe=0:log_path=$(cd "$folder" && pwd)/report CHECKED_THREADS=3
LD_PRELOAD=$early "$python" -W ignore "$here/against_dense.py" "$folder/tree" "$@" || true
found=$(find "$folder" -maxdepth 1 -name 'report*' | wc -l)
echo "$found reports of the $kind checks"
find "$folder" -maxdepth 1 -name 'report*' | head -3 | while read -r report; do echo "== $report"; head -40 "$report"; done
[ "$found" = 0 ]
