# Talla de vestir: saya, manto bordado, aureola de estrellas y siete espadas
def bordado(n=1024):
    y,x=np.mgrid[0:n,0:n]/n;X=abs(x-.5)*2;Y=(y*2)%1;q=np.zeros((n,n))
    for (cx,cy,k,s) in((.0,.5,8,.34),(1.,.0,6,.30),(1.,1.,6,.30),(.52,.25,5,.17),(.52,.75,5,.17)):
        r=np.hypot(X-cx,(Y-cy));a=np.arctan2(Y-cy,X-cx);pe=s*(.55+.45*abs(np.cos(a*k/2)));q=np.maximum(q,np.clip((pe-r)*40,0,1)*(np.sin(r*150/s*.3)>-.45));q=np.maximum(q,(abs(r-s*1.18)<.012)*1.)
    for f in(1,2):q=np.maximum(q,(abs(X-(.5+.32*np.sin(Y*6.283*f+f)))<.016)*1.)
    for k in range(60):
        cx=.5+.32*np.sin(k/60*6.283+1);cy=k/60;sg=1 if k%2 else -1;q=np.maximum(q,(((X-cx-sg*.06)/.05)**2+((Y-cy)/.012)**2<1)*1.)
    hilo=.75+.25*np.sin((x+y)*n*.55);return q,hilo
q,hi=bordado()
def tela(n,c,k):
    m=mat(n,c,.6);nt=m.node_tree;b=nt.nodes['Principled BSDF'];A=np.array(c)[None,None]**(1/2.2)*(1-q[...,None])+np.array([.80,.60,.26])*hi[...,None]*q[...,None]
    def im(nm,a,cs):
        i=bpy.data.images.new(nm,1024,1024);i.pixels.foreach_set(np.concatenate([np.clip(a,0,1),np.ones((1024,1024,1))],2).astype('f4').ravel());i.filepath_raw=OUT+nm+'.png';i.file_format='PNG';i.save();i.pack();i.colorspace_settings.name=cs;t=nt.nodes.new('ShaderNodeTexImage');t.image=i;return t
    nt.links.new(im(n+'_c',A,'sRGB').outputs[0],b.inputs['Base Color']);sp=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(im(n+'_mr',np.stack([q*0+1,.85-.5*q,q*.85],2),'Non-Color').outputs[0],sp.inputs[0]);nt.links.new(sp.outputs[1],b.inputs['Roughness']);nt.links.new(sp.outputs[2],b.inputs['Metallic']);return m
mh_=tela('saya',(.16,.012,.020),1);mm=tela('mantot',(.008,.007,.014),1)
tu=tunic(hem=.50,fold=9,na=120,nz_=60);sim(tu,24,bend=1.6);objs.append(tu)
for s in'LR':o=sleeve(s,wide=.085);sim(o,20,bend=.7);objs.append(o)
collider(tu,.005);ca=caida('esclavina',mt,[body]+objs,nc,hd['cuello'][2]+.030,.060,lambda a:.27,folds=19,amp=.010,nr=30,seed=2);objs.append(ca)
# encaje rizado alrededor de la cara
a=ang(220);cz=ez-.022;P=np.zeros((5,220,3));bt=bv(body)
for j in range(220):
    sx,sz=np.sin(a[j]),np.cos(a[j]);x=.0605*sx;z=cz+(1.55*e+.022 if sz>0 else cz-L['barbz']-.002)*np.sign(sz)*abs(sz)**.87;h=bt.ray_cast(Vector((x,-1,z)),Vector((0,1,0)));y=min(h[0].y if h[0] else yc,yc)
    for i in range(5):P[i,j]=[x+sx*.0052*i,y-.006-.0025*i+.0042*np.sin(j*.9+i*.4)*(i/4),z+sz*.0052*i]
o=grid('encaje',P,True,mt);objs.append(o)
# manto: desde la frente hasta el suelo, abierto por delante
objs.append(caida('manto',mm,[body]+objs,[0,yc+.012],hz+.020,.02,lambda a:.080+2.1*np.clip((abs(a)-.98)/.22,0,1)**.7,na=170,nr=76,off=.010,flare=.34,folds=10,amp=.045,sg=(3,2.5),seed=6))
# aureola: aro doble, rayos y doce estrellas
v=[];f=[];c=np.array([0,yc+.075,ez+.035])
def aro(r,w):
    b=len(v);n=72
    for k in range(n):
        t=k/n*6.2832;d=np.array([np.sin(t),0,np.cos(t)])
        for (dr,dy) in((-w,0),(0,-w),(w,0),(0,w)):v.append(c+d*(r+dr)+[0,dy,0])
    for k in range(n):
        for q_ in range(4):f.append([b+k*4+q_,b+k*4+(q_+1)%4,b+(k+1)%n*4+(q_+1)%4,b+(k+1)%n*4+q_])
aro(.165,.0045);aro(.187,.0028)
for k in range(60):
    t=(k+.5)/60*6.2832;d=np.array([np.sin(t),0,np.cos(t)]);s=np.array([d[2],0,-d[0]]);l=(.275 if k%5==2 else .232 if k%2 else .214);b=len(v)
    if abs(t-np.pi)<.75:continue
    v+= [c+d*.186-s*.0042,c+d*.186+s*.0042,c+d*l,c+d*.2+[0,-.004,0],c+d*.2+[0,.004,0]];f+=[[b,b+3,b+2],[b+3,b+1,b+2],[b+1,b+4,b+2],[b+4,b,b+2]]
    if k%5==2:
        b=len(v);C_=c+d*(l+.012)
        for q_ in range(16):tt=q_/16*6.2832;rr=.021 if q_%2==0 else .0075;v.append(C_+np.array([np.sin(tt)*rr,0,np.cos(tt)*rr]))
        v+=[C_+[0,-.006,0],C_+[0,.006,0]]
        for q_ in range(16):f+=[[b+q_,b+(q_+1)%16,b+16],[b+(q_+1)%16,b+q_,b+17]]
prim('aureola',v,f,'cabeza')
# corazón con siete espadas
ch=np.array([0,-.0,zs-.12]);tv=np.array([x.co for x in tu.data.vertices]+[x.co for x in ca.data.vertices]);k=(abs(tv[:,2]-ch[2])<.05)&(abs(tv[:,0])<.05);ch[1]=tv[k,1].min()-.012;v=[];f=[];na=18
for i in range(10):
    for j in range(na):th=np.pi*i/9;ph=j/na*6.2832;x=np.sin(th)*np.sin(ph);y=np.sin(th)*np.cos(ph);z=np.cos(th);v.append(ch+np.array([x*.030*(1+.25*z)*1.0,-y*.017,z*.033+.012*abs(x)*(z>0)]))
for i in range(9):
    for j in range(na):f.append([i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j])
o=prim('corazon',v,f,'pecho',mat('corazon',(.28,.008,.012),.22,.3));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
v=[];f=[];v2=[];f2=[]
def box(V_,F_,p,d,s,n,l,w,h,w2=None):
    b=len(V_);w2=w if w2 is None else w2
    for (t,ww) in((0,w),(l,w2)):
        for (a_,b_) in((-1,-1),(1,-1),(1,1),(-1,1)):V_.append(p+d*t+s*a_*ww+n*b_*h)
    F_+= [[b,b+1,b+2,b+3],[b+7,b+6,b+5,b+4]]+[[b+i,b+4+i,b+4+(i+1)%4,b+(i+1)%4] for i in range(4)]
for k,t in enumerate(np.radians([-128,-100,-68,-0,68,100,128])):
    d=np.array([np.sin(t),-.62,np.cos(t)]);d/=np.linalg.norm(d);s=np.cross(d,[0,1,0]);s/=np.linalg.norm(s);n=np.cross(d,s);p=ch+d*.012;L_=.15 if k!=3 else .11
    box(v2,f2,p,d,s,n,L_,.0022,.0014,.0052);q_=p+d*L_;box(v,f,q_,d,s,n,.006,.024,.004);box(v,f,q_+d*.006,d,s,n,.036,.004,.004,.0032);box(v,f,q_+d*.042,d,s,n,.012,.007,.007,.004)
prim('punos',v,f,'pecho');prim('hojas',v2,f2,'pecho',mat('acero',(.62,.62,.64),.25,1))
