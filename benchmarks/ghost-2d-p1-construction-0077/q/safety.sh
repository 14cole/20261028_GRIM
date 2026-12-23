set -eu
gcc "$@" -std=c99 -O1 -ffp-contract=off -fno-omit-frame-pointer -no-pie -fsanitize=address,undefined -fno-sanitize-recover=all -Irc/ghost_backend/twod/assembly/native q/safety.c -o logs/check_native -lm
logs/check_native
