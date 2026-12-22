set -eu
gcc -O3 -std=c11 -fPIC -shared -Wall -Wextra -Werror -ffp-contract=off panels.c -lm -o libpanels.so
