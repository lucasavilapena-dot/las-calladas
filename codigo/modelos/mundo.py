import sys,json,numpy as np,bpy,mathutils,time
OUT='./out/';t0=time.time();pi=np.pi
G={}# material -> (verts, caras, uvs, suave)
def add(m,v,f,uv=None,smooth=False):
    g=G.setdefault(m+('*' if smooth else ''),[[],[],[]]);b=len(g[0]);v=[tuple(map(float,p)) for p in v];g[0]+=v
    for q in f:
        g[1].append([i+b for i in q])
        if uv is None:
            P=np.array([v[i] for i in q]);n=np.cross(P[1]-P[0],P[2]-P[0]);a=np.argmax(abs(n));s=ESC.get(m,.4)
            g[2]+=[((p[1],p[2]) if a==0 else (p[0],p[2]) if a==1 else (p[0],p[1])) for p in P*s]
        else:g[2]+=[uv[i] for i in q]
ESC=dict(sillar=.36,barro=.55,losa=.42,cal=.30,madera=.55,tierra=.35,tela=1.2,oro=.9,hierro=1,cera=1,morado=1,ceramica=1)
def quad(m,a,b,c,d):add(m,[a,b,c,d],[[0,1,2,3]])
def box(m,x0,y0,z0,x1,y1,z1,rot=0,skip=''):
    c=np.array([(x0+x1)/2,(y0+y1)/2]);h=np.array([(x1-x0)/2,(y1-y0)/2]);C,S=np.cos(rot),np.sin(rot);v=[]
    for z in(z0,z1):
        for (i,j) in((-1,-1),(1,-1),(1,1),(-1,1)):p=h*[i,j];v.append((c[0]+C*p[0]-S*p[1],c[1]+S*p[0]+C*p[1],z))
    f=[('b',[3,2,1,0]),('t',[4,5,6,7]),('s',[0,1,5,4]),('e',[1,2,6,5]),('n',[2,3,7,6]),('w',[3,0,4,7])];add(m,v,[q for k,q in f if k not in skip])
def lathe(m,x,y,prof,n=16,smooth=True,uvs=1.):
    v=[];uv=[];L=0
    for i,(r,z) in enumerate(prof):
        if i:L+=np.hypot(r-prof[i-1][0],z-prof[i-1][1])
        for k in range(n+1):a=k/n*2*pi;v.append((x+r*np.cos(a),y+r*np.sin(a),z));uv.append((k/n*uvs,L*.4))
    add(m,v,[[i*(n+1)+k,i*(n+1)+k+1,(i+1)*(n+1)+k+1,(i+1)*(n+1)+k] for i in range(len(prof)-1) for k in range(n)],uv,smooth)
rooms={};walk=[];obst=[];luces=[];velas=[];info={}
def solid(x0,y0,x1,y1):obst.append([min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)])
def wall(m,p,q,h,ops=(),z0=0,zoc=None):
    """pared de p a q (interior a la izquierda), con huecos (s, ancho, alto, base)"""
    p=np.array(p,float);q=np.array(q,float);L=np.linalg.norm(q-p);d=(q-p)/L;P=lambda s,z:(*(p+d*s),z);cur=0
    seg=[]
    for (s,w,a,b) in sorted(ops):seg.append((cur,s-w/2,z0,h));seg.append((s-w/2,s+w/2,a,h));(b>z0) and seg.append((s-w/2,s+w/2,z0,b));cur=s+w/2
    seg.append((cur,L,z0,h))
    for a,b,lo,hi in seg:
        if b-a<.01 or hi-lo<.01:continue
        cuts=[lo]+([zoc[1]] if zoc and lo<zoc[1]<hi else [])+[hi]
        for l,u in zip(cuts[:-1],cuts[1:]):quad(zoc[0] if zoc and u<=zoc[1] else m,P(a,l),P(b,l),P(b,u),P(a,u))
def room(n,x0,y0,x1,y1,h,fl,wl,ce='plano',ops={},zoc=None):
    rooms[n]=[x0,y0,x1,y1,h];walk.append([x0,y0,x1,y1]);quad(fl,(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0));W,H=x1-x0,y1-y0;hw=h
    S=lambda k:[(o[0],*o[1:]) for o in ops.get(k,())]
    # s: y=y0 mirando a norte
    wall(wl,(x1,y0),(x0,y0),hw,[(x1-o[0],o[1],o[2],o[3]) for o in ops.get('s',())],0,zoc);wall(wl,(x0,y1),(x1,y1),hw,[(o[0]-x0,o[1],o[2],o[3]) for o in ops.get('n',())],0,zoc)
    wall(wl,(x0,y0),(x0,y1),hw,[(o[0]-y0,o[1],o[2],o[3]) for o in ops.get('w',())],0,zoc);wall(wl,(x1,y1),(x1,y0),hw,[(y1-o[0],o[1],o[2],o[3]) for o in ops.get('e',())],0,zoc)
    if ce=='plano':quad('cal',(x0,y1,h),(x1,y1,h),(x1,y0,h),(x0,y0,h))
    if ce=='vigas':
        quad('madera',(x0,y1,h),(x1,y1,h),(x1,y0,h),(x0,y0,h));k=int(max(W,H)/1.1)
        for i in range(k):
            t=(i+.5)/k
            if H>W:box('madera',x0,y0+H*t-.1,h-.24,x1,y0+H*t+.1,h,skip='t')
            else:box('madera',x0+W*t-.1,y0,h-.24,x0+W*t+.1,y1,h,skip='t')
def door(x,y,ax,w=1.3,h=2.3,t=.5,mat='sillar',arch=True):
    """paso entre salas: jambas y dintel. ax='x' si el muro es perpendicular a y"""
    a,b=(w/2,t/2+.02);
    if ax=='x':walk.append([x-w/2,y-t/2-.3,x+w/2,y+t/2+.3]);J=[(x-a-.16,y-b,x-a,y+b),(x+a,y-b,x+a+.16,y+b)];quad('sillar',(x-a,y-b,.002),(x+a,y-b,.002),(x+a,y+b,.002),(x-a,y+b,.002));L=(x-a-.16,y-b,x+a+.16,y+b)
    else:walk.append([x-t/2-.3,y-w/2,x+t/2+.3,y+w/2]);J=[(x-b,y-a-.16,x+b,y-a),(x-b,y+a,x+b,y+a+.16)];quad('sillar',(x-b,y-a,.002),(x+b,y-a,.002),(x+b,y+a,.002),(x-b,y+a,.002));L=(x-b,y-a-.16,x+b,y+a+.16)
    for j in J:box(mat,j[0],j[1],0,j[2],j[3],h)
    box(mat,L[0],L[1],h,L[2],L[3],h+.22)
D=lambda s,w=1.62,h=2.52:(s,w,h,0)
def vela(x,y,z,h=.12,luz=0,r=.018):
    lathe('cera',x,y,[(r*1.25,z),(r,z+.006),(r,z+h*.8),(r*.75,z+h),(0,z+h*.96)],7);velas.append([x,y,z+h+.02,h]);
    if luz:luces.append([x,y,z+h+.10,luz,1.,.52,.20])
def candelabro(x,y,h=1.35,n=3,luz=6):
    lathe('hierro',x,y,[(.15,0),(.15,.02),(.03,.06),(.014,.15),(.012,h-.1),(.03,h-.06),(.012,h-.02),(.012,h)],8)
    for k in range(n):
        q=(k-(n-1)/2)*.14;box('hierro',x+q-.07,y-.008,h-.01,x+q+.07,y+.008,h+.006);lathe('hierro',x+q,y,[(.0,h),(.035,h+.012),(.038,h+.025)],8);vela(x+q,y,h+.02,.14-.03*((k*7)%3))
    luces.append([x,y,h+.32,luz,1.,.52,.20]);solid(x-.14,y-.14,x+.14,y+.14)
def cruz(x,y,z,s=.5,m='madera',eje='x'):
    if eje=='x':box(m,x-.03*s*2,y-.02,z,x+.03*s*2,y+.02,z+s);box(m,x-s*.32,y-.02,z+s*.62,x+s*.32,y+.02,z+s*.74)
    else:box(m,x-.02,y-.03*s*2,z,x+.02,y+.03*s*2,z+s);box(m,x-.02,y-s*.32,z+s*.62,x+.02,y+s*.32,z+s*.74)
# ============ CLAUSTRO
g,o=6.,9.2;h=4.1
quad('tierra',(-g,-g,-.05),(g,-g,-.05),(g,g,-.05),(-g,g,-.05));walk.append([-g,-g,g,g])
for (a,b,c,d) in((-o,-o,o,-g),(-o,g,o,o),(-o,-g,-g,g),(g,-g,o,g)):quad('barro',(a,b,0),(c,b,0),(c,d,0),(a,d,0));walk.append([a,b,c,d])
rooms['claustro']=[-o,-o,o,o,h]
opS=[D(0),D(-7.5)];opN=[D(0)];opW=[D(-5)];opE=[D(5)]
wall('cal',(o,-o),(-o,-o),h,[(o-s[0],*s[1:]) for s in opS],0,('sillar',1.1));wall('cal',(-o,o),(o,o),h,[(s[0]+o,*s[1:]) for s in opN],0,('sillar',1.1));wall('cal',(-o,-o),(-o,o),h,[(s[0]+o,*s[1:]) for s in opW],0,('sillar',1.1));wall('cal',(o,o),(o,-o),h,[(o-s[0],*s[1:]) for s in opE],0,('sillar',1.1))
def boveda(x0,y0,x1,y1,z,r,n=12):
    v=[];uv=[]
    for i in range(n+1):
        for j in range(n+1):
            a=i/n*2-1;b=j/n*2-1;zz=z+r*max(np.sqrt(max(0,1-a*a)),np.sqrt(max(0,1-b*b)));v.append((x0+(x1-x0)*i/n,y0+(y1-y0)*j/n,zz));uv.append(((x0+(x1-x0)*i/n)*.3,(y0+(y1-y0)*j/n)*.3))
    add('cal',v,[[i*(n+1)+j,i*(n+1)+j+1,(i+1)*(n+1)+j+1,(i+1)*(n+1)+j] for i in range(n) for j in range(n)],uv,False)
    for s in(1,-1):# nervios cruzados
        k=14;pts=[]
        for i in range(k+1):
            t=i/k*2-1;pts.append(np.array([x0+(x1-x0)*(t+1)/2,y0+(y1-y0)*((t*s)+1)/2,z+r*np.sqrt(max(0,1-t*t))-.005]))
        for p,q in zip(pts[:-1],pts[1:]):
            d=q-p;w=np.cross(d,[0,0,1.]);w/=np.linalg.norm(w)+1e-9;w=w*.07;dn=np.array([0,0,-.09]);add('sillar',[p-w,p+w,p+w*.6+dn,p-w*.6+dn,q-w,q+w,q+w*.6+dn,q-w*.6+dn],[[0,3,7,4],[3,2,6,7],[2,1,5,6]])
zv=2.65;rv=1.2
for i in range(4):
    a=-g+3*i
    for (b0,b1) in((-o,-g),(g,o)):boveda(a,b0,a+3,b1,zv,rv);boveda(b0,a,b1,a+3,zv,rv)
for a in((-o,-g),(g,o)):
    for b in((-o,-g),(g,o)):boveda(a[0],b[0],a[1],b[1],zv,rv)
def columna(x,y,h,r=.13,pd=.42):
    box('sillar',x-.24,y-.24,pd,x+.24,y+.24,pd+.10);lathe('sillar',x,y,[(r*1.6,pd+.1),(r*1.7,pd+.14),(r*1.3,pd+.2),(r*1.45,pd+.24),(r,pd+.29),(r*.96,h-.32),(r*1.12,h-.30),(r*1.12,h-.27),(r*.98,h-.25),(r*1.15,h-.18),(r*1.65,h-.08),(r*1.75,h-.07)],14,uvs=2);box('sillar',x-.24,y-.24,h-.07,x+.24,y+.24,h)
def arqueria(fix,eje,sgn):
    """cuatro arcos de medio punto sobre antepecho"""
    zi=2.45;R=1.22;t=.22;F=lambda s,d,z:(s,fix+d,z) if eje=='x' else (fix+d,s,z)
    for i in range(4):
        c=-g+3*i+1.5;hole=(i in(1,) );n=16
        if not hole:
            a,b=F(c-1.5,-t,0),F(c+1.5,t,0);box('sillar',min(a[0],b[0]),min(a[1],b[1]),0,max(a[0],b[0]),max(a[1],b[1]),.42);solid(a[0],a[1],b[0],b[1])
        arc=[(c-R*np.cos(k/n*pi),zi+R*np.sin(k/n*pi)) for k in range(n+1)];top=4.45
        for d in(-t,t):
            for (s0,z0),(s1,z1) in zip(arc[:-1],arc[1:]):add('sillar',[F(s0,d,z0),F(s1,d,z1),F(s1,d,top),F(s0,d,top)],[[0,1,2,3] if (d<0)==(eje=='x') else [3,2,1,0]])
            for e in(-1,1):s0,s1=(c-1.5,c-R) if e<0 else (c+R,c+1.5);add('sillar',[F(s0,d,zi),F(s1,d,zi),F(s1,d,top),F(s0,d,top)],[[0,1,2,3] if (d<0)==(eje=='x') else [3,2,1,0]])
        for (s0,z0),(s1,z1) in zip(arc[:-1],arc[1:]):add('sillar',[F(s0,-t,z0),F(s0,t,z0),F(s1,t,z1),F(s1,-t,z1)],[[0,1,2,3] if eje=='x' else [3,2,1,0]])
    for i in range(5):
        s=-g+3*i;p=F(s,0,0)
        if i in(0,4):
            if eje=='x':box('sillar',p[0]-.32,p[1]-.32,0,p[0]+.32,p[1]+.32,4.45);solid(p[0]-.32,p[1]-.32,p[0]+.32,p[1]+.32)
        else:
            if i in(1,2):box('sillar',p[0]-.24,p[1]-.24,0,p[0]+.24,p[1]+.24,.42)
            columna(p[0],p[1],zi);solid(p[0]-.24,p[1]-.24,p[0]+.24,p[1]+.24)
arqueria(-g,'x',1);arqueria(g,'x',-1);arqueria(-g,'y',1);arqueria(g,'y',-1)
# muros altos y tejado hacia el patio
for (a,b,c,d) in((-g,-g,g,-g),(g,g,-g,g),(-g,g,-g,-g),(g,-g,g,g)):
    k=.23;ox,oy=(0,k*np.sign(b)*-1) if b==d else (k*np.sign(a)*-1,0);wall('cal',(a+ox*0,b+0*oy),(c,d),6.4,[],4.45)
for s in(-1,1):
    add('barro',[(-9.6,s*9.6,7.6),(9.6,s*9.6,7.6),(5.5,s*5.5,6.3),(-5.5,s*5.5,6.3)],[[0,1,2,3] if s<0 else [3,2,1,0]]);add('barro',[(s*9.6,-9.6,7.6),(s*9.6,9.6,7.6),(s*5.5,5.5,6.3),(s*5.5,-5.5,6.3)],[[0,1,2,3] if s>0 else [3,2,1,0]])
# pozo
lathe('sillar',0,0,[(1.0,-.05),(1.0,.12),(.82,.14),(.80,.80),(.90,.84),(.90,.94),(.62,.94),(.60,.80),(.60,-1.5)],24,uvs=5);solid(-.9,-.9,.9,.9);lathe('hierro',0,0,[(.6,-1.4),(0,-1.4)],16)
for s in(-1,1):box('hierro',s*.76-.02,-.02,.94,s*.76+.02,.02,2.3)
box('hierro',-.78,-.025,2.28,.78,.025,2.33);lathe('hierro',0,0,[(.09,2.02),(.11,2.05),(.11,2.13),(.09,2.16)],12)
rn=np.random.default_rng(8)
for (x,y) in((-4,-3.2),(-2.6,-3.6),(-4.2,2.9),(-2.7,3.4),(3.9,3.1),(2.6,3.7),(4.1,-3.),(2.8,-3.7),(-4.4,.2),(4.3,.1)):# tumbas de monjas
    r=rn.uniform(-.12,.12);box('tierra',x-.35,y-.85,-.05,x+.35,y+.85,.13,r);box('sillar',x-.05,y+.80,-.05,x+.05,y+.88,.95+rn.uniform(-.1,.15),r);box('sillar',x-.26,y+.80,.58,x+.26,y+.88,.69,r);solid(x-.36,y-.8,x+.36,y+.9)
for s in(-1,1):vela(s*8.95,-6.2*s,1.55,.12,3.2);box('sillar',s*9.2-.0 if s<0 else 8.82,-6.2*s-.14,1.45,-8.82 if s<0 else 9.2,-6.2*s+.14,1.55);
# ============ PORTERÍA Y LOCUTORIO
room('zaguan',-3,-16,3,-9.7,3.4,'barro','cal','vigas',{'n':[D(0)],'e':[D(-14,1.42,2.42)]},('sillar',1.2));door(0,-9.45,'x')
for s in(-1,1):box('madera',s*.72-.70,-15.98,.02,s*.72+.70,-15.86,2.9)
for s in(-1,1):
    for z in(.5,1.3,2.1):box('hierro',s*.72-.66,-15.86,z,s*.72+.66,-15.845,z+.07)
box('madera',-1.5,-15.86,1.05,1.5,-15.72,1.25);solid(-1.6,-16,1.6,-15.7)
box('madera',-2.9,-14.6,.40,-2.35,-11.6,.47);[box('madera',-2.9,y,0,-2.4,y+.08,.4) for y in(-14.5,-11.8)];solid(-2.95,-14.6,-2.3,-11.6);candelabro(2.4,-10.3,1.35,3,5);cruz(-2.97,-13.1,1.7,.8,eje='y')
room('locutorio',3.5,-16,9,-9.7,3.1,'barro','cal','vigas',{'w':[D(-14,1.42,2.42)]},('sillar',1.));door(3.25,-14,'y',1.1,2.2)
xg=6.7
box('sillar',xg-.12,-16,0,xg+.12,-9.7,.95,skip='b');box('sillar',xg-.12,-16,2.25,xg+.12,-9.7,3.1);box('sillar',xg-.12,-16,.95,xg+.12,-14.1,2.25);box('sillar',xg-.12,-11.6,.95,xg+.12,-9.7,2.25);solid(xg-.35,-16,xg+.35,-9.7)
for k in range(13):y=-14.1+2.5*(k+.5)/13;box('hierro',xg-.014,y-.014,.95,xg+.014,y+.014,2.25)
for k in range(6):z=.95+1.3*(k+.5)/6;box('hierro',xg-.010,-14.1,z-.012,xg+.010,-11.6,z+.012)
box('madera',4.6,-13.3,.42,5.1,-12.4,.48);[box('madera',x,y,0,x+.05,y+.05,.42) for x in(4.62,5.03) for y in(-13.28,-12.47)];solid(4.6,-13.3,5.1,-12.4);vela(6.45,-14.4,.95,.1,2.2);luces.append([8.6,-10.4,2.5,1.1,.45,.6,1.])
# ============ DESPENSA, COCINA, REFECTORIO
room('despensa',-9.2,-16,-3.5,-9.7,3.1,'barro','cal','vigas',{'n':[D(-7.5)],'w':[D(-13)]});door(-7.5,-9.45,'x')
for i in range(3):
    z=.5+.55*i;box('madera',-5.2+0,-15.95,z,-3.55,-15.5,z+.04)
    for k in range(6):lathe('ceramica',-5.05+k*.27,-15.72,[(.0,z+.04),(.07,z+.04),(.10,z+.14),(.10,z+.2),(.055,z+.28),(.065,z+.3)],10)
solid(-5.3,-16,-3.5,-15.45)
for (x,y) in((-4.1,-10.4),(-4.9,-10.3),(-4.3,-11.2)):lathe('ceramica',x,y,[(.0,0),(.22,0),(.36,.35),(.34,.7),(.16,.95),(.19,1.)],16);solid(x-.32,y-.32,x+.32,y+.32)
room('cocina',-17.5,-16,-9.7,-8.5,3.6,'barro','cal','vigas',{'e':[D(-13)],'n':[D(-15.5)]},('sillar',.9));door(-9.45,-13,'y')
box('sillar',-15.2,-16,0,-12.0,-14.7,.55);box('sillar',-15.2,-16,.55,-14.8,-14.7,1.9);box('sillar',-12.4,-16,.55,-12.0,-14.7,1.9);add('cal',[(-15.4,-14.5,1.9),(-11.8,-14.5,1.9),(-12.6,-15.6,3.6),(-14.6,-15.6,3.6),(-15.4,-16,1.9),(-11.8,-16,1.9),(-12.6,-16,3.6),(-14.6,-16,3.6)],[[0,1,2,3],[4,0,3,7],[1,5,6,2],[1,0,4,5]]);solid(-15.3,-16,-11.9,-14.6);luces.append([-13.6,-15.1,.95,9,1.,.30,.07]);info['ascuas']=[-13.6,-15.3,.6];lathe('hierro',-13.6,-15.3,[(.0,1.0),(.2,1.02),(.3,1.2),(.28,1.4),(.3,1.42)],14);box('hierro',-13.61,-15.31,1.4,-13.59,-15.29,1.9)
for k in range(7):a=k*.9;box('madera',-13.6+.25*np.cos(a)-.25,-15.3+.12*np.sin(a)-.04,.55+.03*k,-13.6+.25*np.cos(a)+.25,-15.3+.12*np.sin(a)+.04,.63+.03*k,a)
def mesa(x0,y0,x1,y1,h=.78,m='madera'):
    box(m,x0,y0,h-.07,x1,y1,h);solid(x0,y0,x1,y1)
    for x in(x0+.08,x1-.18):
        for y in(y0+.08,y1-.18):box(m,x,y,0,x+.1,y+.1,h-.07)
mesa(-14.8,-12.8,-12.4,-11.6);[lathe('ceramica',x,y,[(0,.78),(.08,.78),(.13,.84),(.12,.845),(.07,.80)],12) for x,y in((-14.3,-12.2),(-13.2,-12.),(-12.9,-12.5))];vela(-13.7,-12.3,.78,.11,3)
info['soga']=[-16.9,-9.4,1.35];box('madera',-17.45,-9.6,1.6,-17.2,-9.2,1.7);box('madera',-17.45,-9.44,1.66,-16.9,-9.36,1.74)
def armario(x,y,rot,nm,w=1.2,d=.7,h=2.1):
    hx,hy=(w/2,d/2) if rot%180==0 else (d/2,w/2);box('madera',x-hx,y-hy,0,x+hx,y+hy,h);dx,dy={0:(0,-1),180:(0,1),90:(1,0),270:(-1,0)}[rot];solid(x-hx,y-hy,x+hx,y+hy)
    box('madera',x-hx-.05,y-hy-.05,h,x+hx+.05,y+hy+.05,h+.08);px,py=(1,0) if dx==0 else (0,1)
    for s in(-1,1):
        cx,cy=x+dx*hx+px*s*w/4,y+dy*hy+py*s*w/4;a,b=(w/4-.03,.02) if dx==0 else (.02,w/4-.03);box('madera',cx-a,cy-b,.12,cx+a,cy+b,h-.1);e=.8
        for k in range(5):z=1.35+k*.09;a2,b2=(a*.7,.03) if dx==0 else (.03,b*.7);box('hierro',cx-a2,cy-b2,z,cx+a2,cy+b2,z+.025)
    info.setdefault('armarios',[]).append([nm,x+dx*(hx+.45 if dx else 0),y+dy*(hy+.45 if dy else 0),x,y,dx,dy])
armario(-10.2,-9.6,270,'cocina')
room('refectorio',-17.5,-8,-9.7,9,4.4,'barro','cal','vigas',{'e':[D(-5)],'s':[D(-15.5)],'w':[(-3,1.2,3.6,2.),(2,1.2,3.6,2.),(6.5,1.2,3.6,2.)]},('sillar',1.3));door(-9.45,-5,'y');door(-15.5,-8.25,'x')
for x in(-15.9,-11.9):
    mesa(x-.45,-5,x+.45,6.5)
    for s in(-1,1):box('madera',x+s*.8-.16,-4.8,.42,x+s*.8+.16,6.3,.48);[box('madera',x+s*.8-.12,y,0,x+s*.8+.12,y+.08,.42) for y in(-4.6,.8,6.1)];solid(x+s*.8-.16,-4.8,x+s*.8+.16,6.3)
    for k in range(9):y=-4.3+k*1.25;lathe('ceramica',x+(.2 if k%2 else -.2),y,[(0,.78),(.07,.78),(.115,.83),(.108,.833),(.06,.795)],12);k%3==0 and lathe('ceramica',x,y+.5,[(0,.78),(.045,.78),(.06,.88),(.035,.97),(.045,1.)],10)
vela(-15.9,-2.,.78,.12,3.2);vela(-11.9,4.4,.78,.1,3.2);
box('madera',-14.3,7.2,0,-12.7,8.95,1.0);box('madera',-14.4,7.1,1.0,-12.6,7.18,1.95);box('madera',-14.4,7.1,1.,-14.32,9,1.95);box('madera',-12.68,7.1,1.,-12.6,9,1.95);solid(-14.4,7.1,-12.6,9);cruz(-13.5,8.96,2.6,1.2);armario(-17.05,7.9,90,'refectorio')
# ============ CELDAS Y SALA CAPITULAR
cy=[-7.5+3.3*k for k in range(5)]
room('pasillo',9.7,-9,12.1,9,3.,'barro','cal','plano',{'w':[D(5)],'s':[D(10.9)],'e':[D(y,1.32,2.32) for y in cy]},('sillar',.9));door(9.45,5,'y');door(10.9,-9.25,'x')
for k in range(6):
    y=-9+3.6*(k);  y<9 and box('sillar',9.7,y-.11,2.72,12.1,y+.11,3.0,skip='t')
for k,y in enumerate(cy):
    room(f'celda{k}',12.6,y-1.45,16,y+1.45,2.7,'barro','cal','plano',{'w':[D(y,1.32,2.32)],'e':[(y,.5,1.95,1.35)]});door(12.35,y,'y',1.0,2.1)
    if k!=2:
        box('madera',13.6,y-1.4,.30,15.8,y-.6,.38);box('madera',13.55,y-1.42,0,13.63,y-.58,.6);box('madera',15.78,y-1.42,0,15.86,y-.58,.95);solid(13.5,y-1.45,15.9,y-.55);r=rn.uniform(-.03,.03);v=[];n_=14
        for i in range(n_+1):
            for j in range(9):u=i/n_;w=j/8;v.append((13.62+2.15*u,y-1.42+.86*w,.38+.13*(1-(2*w-1)**6)+.02*np.sin(u*17+w*7)*np.sin(w*9+u*4)))
        add('tela',v,[[i*9+j,(i+1)*9+j,(i+1)*9+j+1,i*9+j+1] for i in range(n_) for j in range(8)],None,True)
    cruz(15.97,y+.6 if k!=2 else y,1.5,.5 if k!=2 else .9,eje='y')
armario(13.1,cy[4]+1.05,0,'celda',1.0,.6) if False else None
box('madera',14.2,cy[1]+.8,.0,15.,cy[1]+1.4,.75);solid(14.2,cy[1]+.8,15.,cy[1]+1.4);vela(14.4,cy[1]+1.1,.75,.12,2.6);vela(13.2,cy[4]+1.,0.,.08,1.6);armario(15.6,cy[3]+1.0,270,'celda',.85,.7)
luces.append([10.9,-1.,2.45,2.4,.9,.55,.3]);lathe('hierro',10.9,-1.,[(.0,3.),(.01,3.),(.01,2.62),(.09,2.6),(.11,2.4),(.05,2.36)],10);velas.append([10.9,-1,2.44,.1])
room('capitular',9.7,-16,18,-9.5,4.2,'losa','cal','vigas',{'n':[D(10.9)]},('sillar',1.6))
box('sillar',12.3,-16,0,16.7,-14.2,.18);box('sillar',12.7,-16,.18,16.3,-14.6,.34);solid(12.3,-16,12.9,-14.2);solid(16.1,-16,16.7,-14.2)
X=14.5;box('madera',X-.62,-15.7,.34,X+.62,-14.95,.86);box('madera',X-.7,-15.85,.34,X+.7,-15.7,2.9);[box('madera',X+s*.62-.07,-15.7,.34,X+s*.62+.07,-14.95,1.22) for s in(-1,1)];box('madera',X-.8,-15.9,2.9,X+.8,-15.65,3.05);cruz(X,-15.68,3.1,.7,'oro');solid(X-.75,-15.9,X+.75,-14.9);info['trono']=[X,-15.18,.86]
for x in(12.6,16.4):candelabro(x,-14.0,1.5,5,5.5)
for s,x in((1,9.75),(-1,17.5)):box('madera',x,-14.8,.42,x+.45,-10.8,.5);box('madera',x if s>0 else x+.38,-14.8,.5,x+.07 if s>0 else x+.45,-10.8,1.5);solid(x,-14.8,x+.45,-10.8)
# ============ IGLESIA
ZH=6.2;R=6.;ylo,yhi=9.9,32.
vn=[(y,1.1,5.4,2.9) for y in(14.,19.,24.)]
room('iglesia',-6,ylo,6,yhi,ZH,'losa','cal','no',{'s':[D(0)],'e':[(26,1.62,2.52,0)]+vn,'w':[(28,1.62,2.52,0)]+vn},('sillar',2.2));door(0,9.65,'x',1.3,2.3,.9)
n=20;v=[];uv=[];ny=22
for i in range(ny+1):
    for k in range(n+1):a=k/n*pi;v.append((-6*np.cos(a),ylo+(yhi-ylo)*i/ny,ZH+3.4*np.sin(a)));uv.append((k/n*4.5,(ylo+(yhi-ylo)*i/ny)*.3))
add('cal',v,[[i*(n+1)+k,(i+1)*(n+1)+k,(i+1)*(n+1)+k+1,i*(n+1)+k+1] for i in range(ny) for k in range(n)],uv,True)
for y,s in((ylo,1),(yhi,-1)):add('cal',[(0,y,ZH)]+[(-6*np.cos(k/n*pi),y,ZH+3.4*np.sin(k/n*pi)) for k in range(n+1)],[[0,k+2,k+1] if s<0 else [0,k+1,k+2] for k in range(n)])
for y in(11.5,16.5,21.5,29.6):
    for k in range(n):
        a,b=k/n*pi,(k+1)/n*pi;p=lambda a,r,d:(-r*np.cos(a),y+d,ZH+(3.4-(6-r))*np.sin(a));add('sillar',[p(a,6,-.22),p(b,6,-.22),p(b,5.75,-.22),p(a,5.75,-.22),p(a,6,.22),p(b,6,.22),p(b,5.75,.22),p(a,5.75,.22)],[[0,1,2,3],[7,6,5,4],[3,2,6,7]])
    for s in(-1,1):x=s*5.8;box('sillar',x-.22,y-.3,0,x+.22,y+.3,ZH-.2);box('sillar',x-.3,y-.38,0,x+.3,y+.38,.5);box('sillar',x-.3,y-.38,ZH-.35,x+.3,y+.38,ZH);solid(x-.3,y-.38,x+.3,y+.38)
# bancos
for k in range(6):
    y=12.4+1.55*k
    for s in(-1,1):
        x0,x1=(1.0,4.3) if s>0 else(-4.3,-1.0)
        if (k,s) in((2,1),(4,-1)):continue
        box('madera',x0,y-.18,.42,x1,y+.2,.47);box('madera',x0,y-.26,.47,x1,y-.20,1.0);[box('madera',x,y-.28,0,x+.07,y+.24,.95 if x<0 else .95) for x in(x0,x1-.07)];solid(x0,y-.28,x1,y+.24)
# presbiterio y altar
box('losa',-4.6,27.2,0,4.6,32,.0) if False else None
box('sillar',-1.7,28.9,0,1.7,29.8,1.02);box('tela',-1.75,28.86,1.02,1.75,29.84,1.05);solid(-1.7,28.9,1.7,29.8)
for s in(-1,1):
    for k in range(3):x=s*(.6+.42*k);lathe('oro',x,29.6,[(.07,1.05),(.03,1.1),(.02,1.2),(.035,1.25),(.015,1.3),(.03,1.42)],10);vela(x,29.6,1.42,.22-.03*k)
luces.append([-1.,29.3,1.95,5,1.,.55,.22]);luces.append([1.,29.3,1.95,5,1.,.55,.22])
# retablo
box('oro',-4.4,31.3,0,4.4,32,1.1)
for x in(-4.1,-2.4,2.4,4.1,-1.35,1.35):
    lathe('oro',x,31.25,[(.18,1.1),(.2,1.18),(.13,1.3)]+[(.12+.025*np.sin(t*9),1.3+t*.23) for t in np.arange(0,9.1,.35)]+[(.14,3.45),(.22,3.62),(.22,3.7)],12)
    abs(x)<2.6 and lathe('oro',x,31.3,[(.14,4.),(.1,4.15)]+[(.09+.02*np.sin(t*9),4.15+t*.18) for t in np.arange(0,7.1,.35)]+[(.17,5.6),(.17,5.7)],12)
box('oro',-4.45,31.15,3.7,4.45,32,4.0);box('oro',-2.7,31.2,5.7,2.7,32,5.95);box('oro',-4.3,31.75,1.1,4.3,32,3.7);box('oro',-2.6,31.75,4.,2.6,32,5.7)
for t in np.linspace(.25,pi-.25,19):L=1.5 if int(t*20)%2 else 1.15;d=np.array([np.cos(t),np.sin(t)]);p=np.array([0,5.95]);q=np.array([-d[1],d[0]])*.05;add('oro',[(p[0]+d[0]*.4-q[0],31.5,p[1]+d[1]*.4-q[1]),(p[0]+d[0]*.4+q[0],31.5,p[1]+d[1]*.4+q[1]),(p[0]+d[0]*L,31.45,p[1]+d[1]*L)],[[0,1,2],[2,1,0]])
solid(-4.5,31,4.5,32);info['nichos']=[[-3.25,31.55,1.1],[3.25,31.55,1.1],[0,31.6,1.1]]
# paso de la Dolorosa
px,py=0,25.2;box('madera',px-1.25,py-.95,.12,px+1.25,py+.95,.62);box('oro',px-1.32,py-1.02,.55,px+1.32,py+1.02,.66);box('oro',px-1.3,py-1.0,.1,px+1.3,py+1.0,.16);box('madera',px-.55,py-.5,.66,px+.55,py+.5,.80);solid(px-1.3,py-1.,px+1.3,py+1.);info['paso']=[px,py,.80]
for s in(-1,1):
    for i in range(4):
        for j in range(3):
            if j*.34<1.:vela(px+s*(.62+.17*i),py-.8+.36*j+.1*(i%2),.66,.16+.07*((i*3+j)%4),0,.016)
    luces.append([px+s*.9,py-.75,1.25,6.,1.,.55,.22])
for y in(11.2,):
    for s in(-1,1):lathe('sillar',s*2.2,y-.4,[(.22,0),(.22,.08),(.09,.16),(.08,.75),(.3,.95),(.32,1.02),(.25,1.0),(.0,.92)],16);solid(s*2.2-.3,y-.7,s*2.2+.3,y-.1)
# confesionario
armario(5.25,18.9,270,'iglesia',1.5,1.,2.3)
candelabro(-5.1,23.4,1.5,5,5.5);candelabro(4.9,28.6,1.5,5,5.);candelabro(-4.6,11.,1.4,3,3.)
info['veladas']=[[-5.2,14.2,90],[5.2,13.4,270],[-5.2,19.,90],[-2.9,30.6,0],[11.5,8.2,180],[-7.6,8.2,135],[17.2,-15.2,315]]
for v_ in info['veladas']:solid(v_[0]-.4,v_[1]-.4,v_[0]+.4,v_[1]+.4)
for v_ in info['veladas']:box('sillar',v_[0]-.38,v_[1]-.38,0,v_[0]+.38,v_[1]+.38,.12)
# sacristía
room('sacristia',6.5,22,13,30,3.0,'losa','sillar','vigas',{'w':[D(26)]});door(6.25,26,'y')
mesa(9.2,25.2,11.4,26.8,.95);box('tela',9.1,25.1,.95,11.5,26.9,.97);info['badajo']=[10.3,26.,1.02];vela(9.5,25.4,.97,.13,3);vela(11.1,26.6,.97,.10)
box('madera',7.2,29.3,0,12.4,29.95,1.05);solid(7.2,29.2,12.4,30)
for k in range(5):lathe('oro',7.7+k*1.,29.6,[(.08,1.05),(.02,1.1),(.02,1.2),(.07,1.26),(.08,1.36)],10)
# ============ TORRE
T=(-11.7,25.,-6.5,31.);room('torre',*T,14.,'losa','sillar','plano',{'e':[D(28)],'w':[(28,1.4,12.8,9.9)],'s':[(-9.1,1.6,12.8,9.9)],'n':[(-9.1,1.6,12.8,9.9)]});door(-6.25,28,'y',1.2,2.2)
ramps=[]
def escal(x0,y0,x1,y1,za,zb,eje,sg):
    n=int(round((zb-za)/.2));ramps.append([x0,y0,x1,y1,za,zb,eje,sg])
    for i in range(n):
        t0_,t1_=i/n,(i+1)/n
        if sg<0:t0_,t1_=1-t1_,1-t0_
        z=za+(zb-za)*(i+1)/n
        if eje=='x':box('madera',x0+(x1-x0)*t0_,y0,z-.10,x0+(x1-x0)*t1_,y1,z)
        else:box('madera',x0,y0+(y1-y0)*t0_,z-.10,x1,y0+(y1-y0)*t1_,z)
    # zanca y pasamanos
    pts=[(x0,y0,x1,y1)]
def plano(x0,y0,x1,y1,z):ramps.append([x0,y0,x1,y1,z,z,'x',1]);box('madera',x0,y0,z-.12,x1,y1,z)
w=1.2;x0,y0,x1,y1=T
# empieza en la esquina sureste y sube en sentido horario
escal(x0+w,y0,x1-w,y0+w,0,2.4,'x',-1);plano(x0,y0,x0+w,y0+w,2.4);escal(x0,y0+w,x0+w,y1-w,2.4,4.8,'y',1);plano(x0,y1-w,x0+w,y1,4.8);escal(x0+w,y1-w,x1-w,y1,4.8,7.,'x',1);plano(x1-w,y1-w,x1,y1,7.);escal(x1-w,y0+w,x1,y1-w,7.,9.4,'y',-1)
plano(x0,y0,x1-w,y1,9.4);plano(x1-w,y0,x1,y0+w,9.4);ramps.append([x0,y0,x1,y1,0,0,'x',1])
for (a,b,c,d,z) in((x1-w-.05,y0+w,x1-w,y1,9.4),):
    box('madera',a-.02,b,z+.92,c+.02,d,z+1.0);[box('madera',a,b+(d-b)*k/6-.03,z,c,b+(d-b)*k/6+.03,z+.95) for k in range(7)]
cx,cy_=(x0+x1-w)/2+.2,(y0+y1)/2;info['campana']=[cx,cy_,11.9];info['torre']=[x0,y0,x1,y1];info['cuerda']=[cx,cy_-.0,10.6]
box('madera',x0,cy_-.14,12.9,x1,cy_+.14,13.2)
info['ramps']=ramps
vela(5.7,-8.95,1.5,.12,2.6);box('sillar',5.55,-9.2,1.4,5.85,-8.8,1.5);vela(-3.6,8.95,1.5,.12,2.6);box('sillar',-3.75,8.8,1.4,-3.45,9.2,1.5);vela(8.95,1.2,1.5,.12,2.2);box('sillar',8.8,1.05,1.4,9.2,1.35,1.5);candelabro(-10.6,-.5,1.4,3,4.);vela(-4.9,-15.7,1.09,.12,2.4)
for (a,b,c) in((-8.4,30.5,0.),(-11.4,25.35,2.4),(-7.0,30.7,7.)):vela(a,b,c,.14,3.2)
# cuadros
info['cuadros']=[]
def cuadro(x,y,z,nx,ny,k,s=.55):
    w,h=s,s*1.27;ax=(0,1) if nx else (1,0)
    if nx:box('oro',min(x,x+nx*.04),y-w-.06,z-h-.06,max(x,x+nx*.04),y+w+.06,z+h+.06)
    else:box('oro',x-w-.06,min(y,y+ny*.04),z-h-.06,x+w+.06,max(y,y+ny*.04),z+h+.06)
    info['cuadros'].append([x+nx*.045,y+ny*.045,z,nx,ny,k,w,h])
cuadro(-9.2,1,2.15,1,0,0);cuadro(9.2,-2,2.15,-1,0,1);cuadro(3.6,9.2,2.15,0,-1,2);cuadro(2.98,-12,2.,-1,0,1,.45);cuadro(-9.75,1.,2.4,-1,0,0,.7);cuadro(17.98,-12.6,2.5,-1,0,1,.75);cuadro(9.72,-4,1.75,1,0,2,.35)
# ---------------- malla
sc=bpy.context.scene;[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
COL=dict(hierro=(.045,.042,.04),cera=(.72,.62,.42),morado=(.09,.013,.12),ceramica=(.30,.17,.10));obs=[]
for k,(v,f,uv) in G.items():
    n=k.strip('*');me=bpy.data.meshes.new(k);me.from_pydata(v,[],f);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv,'f4').ravel());me.polygons.foreach_set('use_smooth',[k[-1]=='*']*len(f));me.validate();o=bpy.data.objects.new(k,me);sc.collection.objects.link(o);obs.append(o)
    m=bpy.data.materials.get(n)
    if not m:
        m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.9
        if n in COL:b.inputs['Base Color'].default_value=(*COL[n],1)
        else:t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(OUT+'tex/'+n+'_c.webp');m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
    me.materials.append(m)
for o in obs:o.select_set(True)
bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();W=bpy.context.object;W.name='convento';nf=len(W.data.polygons)
lm=W.data.uv_layers.new(name='LM');W.data.uv_layers.active=lm;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0,area_weight=0,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(margin=.0011,rotate=True,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT')
W.data.calc_loop_triangles();print('caras',nf,'tris',len(W.data.loop_triangles),'luces',len(luces),'velas',len(velas),round(time.time()-t0,1))
json.dump(dict(rooms=rooms,walk=walk,obst=obst,luces=luces,velas=velas,**info),open(OUT+'mundo.json','w'));bpy.ops.wm.save_as_mainfile(filepath=OUT+'mundo.blend')
