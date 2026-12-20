#!/usr/bin/env bash
set -eu
printf '%s\n' 'grain 736 7' 'grain 688 0' 'grain 800 0' 'grain 736 0' 'grain 736 1' 'grain 736 3' 'dual 736 0' 'hot 608 0' 'loss 512 0' 'shell 432 0' | xargs -P3 -n3 sh -ec 'for m in interface lu;do "$P" src/target.py "$0" "$1" "$2" "$m"; done'
