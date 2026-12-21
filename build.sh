set -eu
gcc -std=c11 -O3 -ffp-contract=off -Wall -Wextra -Werror -shared -fPIC moments.c -lm -o libmoments.so
