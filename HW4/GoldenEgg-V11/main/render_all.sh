#!/bin/sh
# Renders the 40 s film in four segments (two at a time), then joins them with the soundtrack.
python3 fight.py --audio || exit 1
( export LP_NUM_THREADS=1; python3 fight.py --range 0 10 --out seg0.mp4 && python3 fight.py --range 10 20 --out seg10.mp4 && touch ok_a ) &
( export LP_NUM_THREADS=1; python3 fight.py --range 20 30 --out seg20.mp4 && python3 fight.py --range 30 40 --out seg30.mp4 && touch ok_b ) &
wait
[ -f ok_a ] && [ -f ok_b ] || { echo FAILED; exit 1; }
printf "file 'seg%s.mp4'\n" 0 10 20 30 > segs.txt
ffmpeg -v error -y -f concat -safe 0 -i segs.txt -i mix.wav -c:v libx264 -preset medium -b:v 9M -maxrate 14M -bufsize 18M -pix_fmt yuv420p -c:a aac -b:a 256k -shortest SlimeDuel-Fight.mp4 || exit 1
echo ALLDONE
