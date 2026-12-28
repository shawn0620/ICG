#!/bin/bash
# render_part.sh start end : renders its frames, starts again after a crash (finished frames are skipped)
for k in 1 2 3 4 5; do .venv/Scripts/python film.py --size 1920x1080 --spp 4 --start $1 --end $2 --out out/frames >> out/render_$1.log 2>&1 && exit 0; echo "restart $k" >> out/render_$1.log; sleep 5; done; exit 1
