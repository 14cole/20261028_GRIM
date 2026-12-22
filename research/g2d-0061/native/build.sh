set -eu
cd "$(dirname "$0")"
for name in panels moments;do
    gcc -O3 -std=c11 -fPIC -shared -Wall -Wextra -Werror -ffp-contract=off "$name.c" -lm -o "lib$name.so"
done
