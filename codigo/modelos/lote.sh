#!/bin/bash
# lote.sh modo nombres...
cd ./src; m=$1; shift
for n in "$@"; do (timeout 110 ../.v/bin/python -W ignore cuerpo.py $n 1024 > ../out/$n.log 2>&1 && timeout 70 ../.v/bin/python -W ignore foto.py ../out/${n}_cuerpo.blend ../out/${n}_$m.png $m >> ../out/$n.log 2>&1) & done; wait
for n in "$@"; do echo "== $n"; grep -v -E '^$|Fra:|Saved|Depre' ../out/$n.log | tail -${T:-6}; done
../.v/bin/python - "$m" "$@" <<'P'
import sys;from PIL import Image
m,*n=sys.argv[1:];I=[Image.open(f'./out/{x}_{m}.png').convert('RGB') for x in n];W=Image.new('RGB',(sum(i.width for i in I),I[0].height));x=0
for i in I:W.paste(i,(x,0));x+=i.width
W.save('./out/hoja.png')
P
