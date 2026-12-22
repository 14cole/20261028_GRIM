set -eu
cp -R -L base lab
"$P" q/split.py
"$P" q/devprobe.py
for k in extreme cyl768 ecc stack solve rows equal full;do
  d=profile/"$k"
  mkdir -p "$d"
  touch "$d"/split
  f=frozen;row=0;col=0;scene=$k
  case $k in
      solve|rows|equal|full) scene=extreme;f=probe;;
  esac
  case $k in
      rows) row=1;;
      equal) row=1;col=.5;;
      full) row=1;col=1;;
  esac
  ROW=$row COL=$col "$P" lab/run.py "$f" "$scene" both 0 "$d" both 1 compressed
  "$P" lab/run.py tools/GHOST "$scene" dense 0 "$d" ref 1 compressed
done
