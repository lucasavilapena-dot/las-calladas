#!/bin/bash
cd ./src
for n in escucha abadesa ines dolorosa; do (timeout 150 ../.v/bin/python -W ignore ropa.py $n > ../out/r_$n.log 2>&1; (timeout 120 ../.v/bin/python -W ignore exporta.py $n > ../out/e_$n.log 2>&1); for m in busto espalda; do timeout 90 ../.v/bin/python -W ignore foto.py ../out/${n}_ropa.blend ../out/${n}_$m.png $m 8 >/dev/null 2>&1; done) & done; wait; for n in escucha abadesa ines dolorosa; do grep -v -E '^$|Read|Info' ../out/r_$n.log | tail -4 | cut -c1-200; done
../.v/bin/python hoja.py escucha_espalda abadesa_espalda ines_espalda dolorosa_espalda; cp ../out/hoja.png ../out/hoja1.png;  ../.v/bin/python hoja.py escucha_busto abadesa_busto ines_busto dolorosa_busto
