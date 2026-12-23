set -eu
mkdir -p data/phy
bash launch large 1 &
(
    bash launch project 1; bash launch tile 1; bash launch series 1
    bash q/resources.sh > logs/resources 2>&1
) &
(
    cases="notch shield ramp magnet backed insert gap loose"
    "$P" challenge/physics.py stock ref data/phy $cases
    "$P" challenge/physics.py rc candidate data/phy $cases
    bash q/deep.sh
) >logs/physical 2>&1 &
(
    cd rc
    "$P" -m unittest discover -s tests
) >logs/suite 2>&1 &
wait
bash launch threads 1
