#!/bin/bash
cd ./src
for n in escucha abadesa ines dolorosa; do (P="../.v/bin/python -W ignore"; $P cuerpo.py $n 2048 > ../out/$n.log 2>&1 && $P ropa.py $n > ../out/r_$n.log 2>&1 && $P exporta.py $n > ../out/e_$n.log 2>&1; [ $n = ines ] && $P ropa.py ines velada > ../out/velada.log 2>&1; $P foto.py ../out/${n}_ropa.blend ../out/${n}_retrato.png busto 16 >/dev/null 2>&1) & done; wait; echo fin > ../out/listo
