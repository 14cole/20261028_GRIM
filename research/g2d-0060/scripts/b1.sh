# audits beside the circle run, then the frozen timing sets one after another on a quiet machine
cd "$(dirname "$0")"
(bash aud.sh rev 0 insert:12:2 foil:9.6:1 disc:3:1.5 & bash aud.sh rev 1 nestle:5.5:1.5 sliver:3:1.5 & bash aud.sh rev 2 whorl:12:2; bash aud.sh base 2 foil:9.6:1 disc:3:1.5 & wait) > aud-60.txt; bash aud.sh base 0 sliver:3:1.5 >> aud-60.txt
while pgrep -f "[w]hy.py diel" >/dev/null; do sleep 5; done
bash p7.sh seven.jsonl base rev "insert 16 2.5" "loose 14 2.5" "strips 22 4" "foil 14 1" "whorl 17 2.5" "ember 8.2 2" "nestle 11 2.5"
