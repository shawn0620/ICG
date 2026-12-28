#!/bin/bash
# prev.sh name cols times size spp : quick look at given seconds
s=${4:-640x360}; mkdir -p out/$1; .venv/Scripts/python film.py --size $s --res $s --spp ${5:-3} --at $3 --out out/$1 --force 2>&1 | grep -i "error\|Trace\|line" | head; f=(); for t in ${3//,/ }; do f+=($(.venv/Scripts/python -c "print('out/$1/%04d.png'%round($t*60))")); done; .venv/Scripts/python sheet.py out/$1.jpg 1280 $2 ${f[@]}
