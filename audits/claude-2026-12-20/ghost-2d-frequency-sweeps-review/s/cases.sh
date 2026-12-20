# the nine benchmark cases of the draft (scripts/benchmark_twod_frequency.py), as fsw.py arguments
declare -A CASE=(
 [trap]="geo=trap2 fs=8,11,16,24,34,46 budget=3.28"
 [pair]="geo=rotated80 fs=6,9,14,18,25,32 budget=3.3 size=-20"
 [foil]="geo=airfoil fs=0.7,1.05,1.4,1.75,2.1,2.45 budget=4.5"
 [blob]="geo=blob3 fs=1.2,1.8,2.4,3,4.6,6.6 budget=3.45"
 [trap-tail]="geo=trap2 fs=8,11,16,46 budget=3.2"
 [pair-tail]="geo=rotated80 fs=6,8,11,32 budget=3.27 size=-20"
 [blob-tail]="geo=blob3 fs=1.2,1.8,2.4,6.6 budget=3.42"
 [foil-tail]="geo=airfoil fs=0.7,1.05,2.45 budget=4.3"
 [control]="geo=rotated80 fs=0.7,1,1.25,1.45,1.65 budget=3.2 size=94 mesh=adaptive"
)
# additional sweeps of this review (not in the draft's benchmark)
CASE[pairhi]="geo=rotated80 fs=28,30,32,34,36,40 budget=6 size=-20"
CASE[traphi]="geo=trap2 fs=40,46,52,60 budget=6"
CASE[blobhi]="geo=blob3 fs=5.6,6.6,7.6 budget=6"
CASE[pairlong]="geo=rotated80 fs=6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,32 budget=3.27 size=-20"
CASE[traplong]="geo=trap2 fs=8,10,12,14,16,18,20,22,24,26,28,30,32,34,46 budget=3.2"
CASE[pairhi4]="geo=rotated80 fs=28,30,32,34 budget=6 size=-20"
CASE[foilmix]="geo=airfoil fs=0.7,1.05,2.45,3.6,4.4 budget=4.3"
CASE[gap]="geo=file:$R/geo/rt_g2e-5.geo fs=4,6,9.6,14 budget=3.3"
CASE[mag]="geo=file:$R/geo/rt_mag.geo fs=3,5,8,12 budget=3.3"
CASE[sheet]="geo=file:$R/geo/sheet100.geo fs=1,2,3,3.75 budget=3.3"
CASE[tilt]="geo=file:$R/geo/tilted60.geo fs=4,7,11.25 budget=3.3"
