set -eu
gcc -O3 -std=c11 -ffp-contract=off -fPIC -shared -Wall -Wextra -Werror q/interval.c -lm -o q/libinterval.so
