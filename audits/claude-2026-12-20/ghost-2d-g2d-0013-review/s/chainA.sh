cd $S/r33
while pgrep -f "s/go.py.*p2144" >/dev/null; do sleep 5; done
python3 -B s/go.py $S/r33/ev/scripts $S/r33/trial2 $S/r33/out/p704 $S/r33/tr petal_850_704 p7 old:43:2245,new:43:2245,new:67:4177,new:211:2245,new:307:2245,new:409:2245
python3 -B s/go.py $S/r33/ev/scripts $S/r33/trial2 $S/r33/out/f2144 $S/r33/tr ferrite_1400_2144 fe old:43:2245,new:43:2245,quarter:43:2245,guard:43:2245,new:211:2245,old:211:2245
python3 -B s/go.py $S/r33/ev/scripts $S/r33/trial2 $S/r33/out/f720 $S/r33/tr ferrite_1400_720 fs old:43:2245,new:43:2245,quarter:43:2245,guard:43:2245,new:211:2245,old:211:2245
