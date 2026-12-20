#!/usr/bin/env bash
# L = revised native library only, B = that same library plus the complete scheduler.
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run_cell() {
 case $2 in main*) g="$BASE";; native*) g="$L";; schedule*) g="$Y";; both*) g="$B";; *) exit 2;; esac
 name=$1
 cap=3.40
 if [ "$name" = generous ];then cap=13.68;name=magnet;fi
 tag=$1-$2
 test ! -e "raw/$tag.json"
 date -u
 G="$g" PYTHONPATH="$g:$PWD/src" "$P" -B src/material.py "$name" "$tag" 1,2,3,4,5,6,7,8,9,10 "$cap" auto 4
}
if [ $# -gt 0 ];then run_cell "$1" "$2";exit;fi
for c in magnet pair coat generous;do
 case "$c" in
 magnet) order="main1 native1 schedule1 both1";;
 pair) order="native1 both1 main1 schedule1";;
 coat) order="schedule1 main1 both1 native1";;
 generous) order="both1 schedule1 native1 main1";;
 esac
 for j in $order;do run_cell "$c" "$j";done
done
for c in coat pair magnet;do
 case "$c" in
 magnet) order="both2 native2 main2";;
 pair) order="main2 both2 native2";;
 coat) order="native2 both2 main2";;
 esac
 for j in $order;do run_cell "$c" "$j";done
done
date -u
