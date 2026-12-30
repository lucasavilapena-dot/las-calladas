import json,struct,base64,os,sys,numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter,median_filter
O='./out/';J='./juego/';b=lambda x:base64.b64encode(x).decode()
D=lambda p:'data:image/webp;base64,'+b(open(p,'rb').read())
# mapa de luz: quita ruido y codifica
L=np.load(O+'lm.npy');lo=np.log(L+1e-4);K=L.max(2)>0
def nlm(a):
    # bilateral separable sobre el logaritmo: respeta sombras y bordes de isla
    g=a.mean(2);s=np.zeros_like(a);w=np.zeros(g.shape)
    for dy in range(-3,4):
        for dx in range(-3,4):
            q=np.roll(a,(dy,dx),(0,1));h=np.roll(g,(dy,dx),(0,1));k=np.exp(-(dx*dx+dy*dy)/7-((h-g)/.55)**2);s+=q*k[...,None];w+=k
    return s/w[...,None]
L=np.exp(nlm(nlm(lo)))-1e-4;L=np.clip(L,0,None);mx=float(np.percentile(L.max(2)[K],99.6));print('Lmax',mx,'mediana',np.median(L[K]))
e=np.clip(L/mx,0,1);e=np.where(e<=.0031308,e*12.92,1.055*e**(1/2.4)-.055);rg=np.random.default_rng(1);e=e*255+rg.random(e.shape)-.5;Image.fromarray(np.clip(e+.5,0,255).astype('u1')[::-1]).save(O+'lm.webp',quality=92);lm=dict(img={'lm.webp':D(O+'lm.webp')},lmax=mx)
A={}
def out(n,d):open(J+n,'w').write('(function(){var A=window.A=window.A||{img:{},glb:{}},d='+json.dumps(d,separators=(',',':'),ensure_ascii=False)+';for(var k in d)if(k=="img"||k=="glb")Object.assign(A[k],d[k]);else A[k]=d[k]})();');print(n,os.path.getsize(J+n)//1024,'KB')
def glb(n):
    x=open(O+n+'.glb','rb').read();l=struct.unpack('<I',x[12:16])[0];g=json.loads(x[20:20+l]);bin_=x[20+l+8:];imgs={};drop=set()
    for i,im in enumerate(g.get('images',[])):
        v=g['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);raw=bin_[o:o+v['byteLength']];drop.add(im['bufferView']);k=f'{n}_{i}.webp';im.pop('bufferView');im['uri']=k
        import io;p=Image.open(io.BytesIO(raw));nm=im.get('name','');
        lim=2048 if nm.endswith('_c') or nm.endswith('_n') else 1024
        if n in('dolorosa',) and ('saya' in nm or 'mantot' in nm):lim=1024
        if max(p.size)>lim:p=p.resize((lim,lim),Image.LANCZOS)
        bf=io.BytesIO();p.convert('RGB').save(bf,'WEBP',quality=84);raw=bf.getvalue();imgs[k]='data:image/webp;base64,'+b(raw)
    nb=b'';m={}
    for i,v in enumerate(g['bufferViews']):
        if i in drop:continue
        o=v.get('byteOffset',0);nb+=b'\0'*(-len(nb)%4);q=dict(v);q['byteOffset']=len(nb);nb+=bin_[o:o+v['byteLength']];m[i]=q
    ks=list(m);ren={k:i for i,k in enumerate(ks)};g['bufferViews']=[m[k] for k in ks]
    for a in g['accessors']:
        if 'bufferView' in a:a['bufferView']=ren[a['bufferView']]
    g['buffers']=[{'byteLength':len(nb)}];js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);nb+=b'\0'*(-len(nb)%4)
    r=struct.pack('<4sII',b'glTF',2,28+len(js)+len(nb))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(nb),b'BIN\0')+nb
    out(n+'.js',dict(glb={n:b(r)},img=imgs))
W=json.load(open(O+'mundo.json'))
r=lambda x:[r(i) for i in x] if isinstance(x,list) else {k:r(v) for k,v in x.items()} if isinstance(x,dict) else round(x,3) if isinstance(x,float) else x
im={f:D(O+'tex/'+f) for f in os.listdir(O+'tex')}
for i,(n,box) in enumerate((('escucha',(110,130,470,587)),('abadesa',(110,120,470,577)),('ines',(100,130,460,587)))):
    a=Image.open(O+n+'_retrato.png').convert('RGB').crop(box).resize((384,488));x=np.asarray(a.filter(ImageFilter.ModeFilter(5))).astype(float)/255;yy,xx=np.mgrid[0:488,0:384];v=np.clip(1.25-np.hypot((xx-192)/230,(yy-215)/290)**2,0,1)[...,None];g=np.random.default_rng(i).random((488,384));g=gaussian_filter(g,(1,3))*2-1;x=(x*np.array([1.15,.95,.68])*.95+.012)*v+g[...,None]*.03;c=np.abs(gaussian_filter(np.random.default_rng(i+5).random((488,384)),4)-.5)<.0011;x[c]*=.45;Image.fromarray((np.clip(x,0,1)*255).astype('u1')).save(O+f'r{i}.webp',quality=86);im[f'r{i}.webp']=D(O+f'r{i}.webp')
for i in range(3,7):im[f'r{i}.webp']=D(O+f'r{i}.webp') # retratos alterados: src/retratos.py
out('convento.js',dict(datos=r(W),lmax=lm['lmax'],img={**im,**lm['img']}))
for n in('mundo','escucha','dolorosa','abadesa','ines','velada'):glb(n)
F='./fuentes/'
h=open('./src/pagina.html').read().replace('@@RM',b(open(F+'rm.woff2','rb').read())).replace('@@IT',b(open(F+'it.woff2','rb').read()));open(J+'index.html','w').write(h)
