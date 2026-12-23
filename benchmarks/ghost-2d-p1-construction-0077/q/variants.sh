set -eu
N=ghost_backend/twod/assembly/native
test ! -e wave
cp -rL rc wave
# Local lab control. Disable only the new seven-point vectorization.
sed -i 's/int wide = fast && q==7 && WIDE_AVAILABLE();/int wide = 0;/' wave/$N/far.c
grep -q 'int wide = 0;' wave/$N/far.c
gcc -O3 -std=c99 -ffp-contract=off -fPIC -shared wave/$N/far.c -o wave/$N/libghost_far.so -lm
gcc -O3 -std=c99 -ffp-contract=off -fPIC -shared -DGHOST_NO_AVX rc/$N/far.c -o logs/scalar.so -lm
