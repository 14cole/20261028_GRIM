set -eu
for a in stock rc;do
 (cd "$a" && "$P" -m unittest discover -s tests >"$D/logs/test-$a" 2>&1)
done
