set -eu
cd "$K"
source src/env.sh "$X"
"$P" -B "$D/live.py" streamtest bidesk rebuild 2
"$P" -B "$D/live.py" monorep mono rebuild 2
"$P" -B "$D/campaign.py" seq
"$P" -B "$D/campaign.py" desk
"$P" -B "$D/campaign.py" firstthen:guard:1 biok:none:2 bifirst:rebuild:1 bilast:rebuild:4
"$P" -B "$D/campaign.py" biskip:skip:2 bitwice:twice:2 biclean:none:0
"$P" -B "$D/campaign.py" mnone:none:0 mfirst:rebuild:1 mlast:rebuild:4 mlate:rebuild:2
"$P" -B "$D/campaign.py" guarded:guard:2 jump:skip:2 twice:twice:2 guardlast:guard:4
