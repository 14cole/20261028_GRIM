cd $S/r33
while pgrep -f s/chainC.sh >/dev/null; do sleep 5; done
python3 -B s/den.py $S/r32/t/base sx e trio_730_1024 exact=1
python3 -B s/den.py $S/r32/t/base sx e knot_730_2048 exact=1
python3 -B s/go.py $S/r33/sx $S/r33/trial2 $S/r33/out/trio $S/r33/tr trio_730_1024 tr old:43:2245,new:43:2245,old:67:2245,new:67:2245,new:211:2245,new:307:2245,new:409:2245,new:503:2245
python3 -B s/go.py $S/r33/sx $S/r33/trial2 $S/r33/out/knot $S/r33/tr knot_730_2048 kn old:43:2245,new:43:2245,old:67:2245,new:67:2245,new:211:2245,new:307:2245,new:409:2245,new:503:2245
